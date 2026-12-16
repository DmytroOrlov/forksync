"""Directed operator commands registered by the existing CLI."""

import sqlite3

from ..git_engine import GitRepository
from ..outcomes import ForksyncError
from .config import DirectedConfig
from .controller import _interrupt_event, _lock, drive_batch, init_batch, retire_batch, status
from .native import probe_runtime
from .state import DirectedStore, hold, state_directory


def register(subparsers):
    directed = subparsers.add_parser("directed", help="maintain a selected fork endpoint")
    commands = directed.add_subparsers(dest="directed_command", required=True)
    for name in ("probe", "init", "run", "resume", "status", "interrupt", "retire"):
        parser = commands.add_parser(name)
        parser.add_argument("--checkout", required=True)
        parser.add_argument("--json", dest="json_output", action="store_true")
        if name in {"probe", "init", "resume"}:
            parser.add_argument("--config", required=name != "resume")
        if name == "run":
            source = parser.add_mutually_exclusive_group(required=True)
            source.add_argument("--config")
            source.add_argument("--target", metavar="COMMIT", help="start a fresh update from the accepted pair")
            parser.add_argument("--engineering-context", metavar="PATH")
            parser.add_argument("--scope", help="authorize this update under the full fork contract, local delivery only")
        if name == "retire":
            parser.add_argument("--run-id", required=True)
            parser.add_argument("--reason", required=True)
        if name == "resume":
            parser.add_argument("--run-id")
            parser.add_argument("--recover-prompt", metavar="EFFECT_ID")
            parser.add_argument("--confirm-reboot", action="store_true",
                                help="confirm this Mac restarted after the selected dispatch")
            parser.add_argument("--engineering-context", metavar="PATH")
            parser.add_argument("--replace-model", action="append", default=[])


def handle(args):
    if args.directed_command in {"run", "resume"}:
        # Keep repeated signals harmless through lock release and JSON emission.
        with _interrupt_event() as interrupted:
            return _handle(args, interrupted)
    return _handle(args)


def _handle(args, interrupted=None):
    from ..cli import _emit, _error_payload, _state_path, cmd_interrupt, check_legacy_effects

    name = args.directed_command
    command = f"directed {name}"
    try:
        if name == "init":
            payload = init_batch(args.checkout, args.config,
                                 check_legacy=lambda lock, repo: check_legacy_effects(lock, _state_path(None)))
            if payload["status"] == "active":
                payload["status"] = "partial"
        elif name == "run" and args.target is not None:
            payload = init_batch(args.checkout, None, target=args.target, scope=args.scope,
                                 engineering_context=args.engineering_context, interrupted=interrupted)
        elif name == "run" and (args.scope is not None or args.engineering_context is not None):
            hold("DIRECTED_CONFIG_INVALID", "--scope and initial --engineering-context require --target")
        elif name in {"run", "resume"}:
            payload = drive_batch(args.checkout, args.config, interrupted=interrupted, run_id=getattr(args, "run_id", None),
                                  recover_prompt=getattr(args, "recover_prompt", None),
                                  confirm_reboot=getattr(args, "confirm_reboot", False),
                                  engineering_context=getattr(args, "engineering_context", None),
                                  replace_model=getattr(args, "replace_model", ()))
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
        }.get(payload["status"], 6)
        if payload.get("blocker") and name != "status":
            code = 3
        return _emit(dict(payload, command=command, exit_code=code), as_json=args.json)
    except ForksyncError as exc:
        payload = _error_payload(command, exc)
        if payload["exit_code"] == 3:
            payload.update(blocker=exc.as_dict(), next_action=exc.next_action)
        return _emit(payload, as_json=args.json)
    except (OSError, ValueError, sqlite3.Error) as exc:
        return _emit({"command": command, "status": "failed", "exit_code": 2,
                      "detail": f"directed state or input could not be read ({type(exc).__name__})"}, as_json=args.json)
