"""ForkSync v0.1 operator CLI.

A thin surface over the store and the maintenance controller.  It never
duplicates controller logic; it loads operator inputs, acquires the canonical
repository lock, drives the controller, and reports compact JSON outcomes with
stable exit codes.  Status is actionable without database inspection.
"""

from __future__ import annotations

import argparse
from contextlib import closing
import json
import os
import signal
import sqlite3
import sys
import uuid
from pathlib import Path
from typing import Any, Sequence

from .git_engine import GitRepository
from .directed import cli as directed_cli
from .directed.state import canonical, digest, protected_bytes, refuse_directed_owner, write_once
from .maintenance import MaintenanceRequest, _Interrupt, maintain, recover_run
from .outcomes import ForksyncError, Hold, SecurityViolation
from .project_inputs import load_project_inputs
from .runtime.authority import load_native_profile
from .runtime.native import NativeProcess, observe_process, verify_executable
from .runtime.authority import prepare_native_environment
from .store import RepositoryLock, Store

# Stable exit codes for the v0.1 CLI.  They distinguish the bounded outcomes
# the product must report without inspecting the database.
EXIT_OK = 0
EXIT_PARTIAL = 1
EXIT_FAILED = 2
EXIT_HOLD = 3
EXIT_INVALID_INPUT = 4
EXIT_SECURITY = 5
EXIT_FATAL = 6

DEFAULT_STATE_PATH = "~/.local/state/forksync/forksync.db"
STATE_ENV_VAR = "FORKSYNC_STATE"


def _state_path(value: str | None) -> Path:
    if value is not None:
        return Path(value).expanduser()
    configured = os.environ.get(STATE_ENV_VAR)
    if configured:
        return Path(configured).expanduser()
    return Path(DEFAULT_STATE_PATH).expanduser()


def _emit(payload: dict[str, Any], *, as_json: bool) -> int:
    if as_json:
        print(json.dumps(payload, sort_keys=True, default=str))
    else:
        print(f"ForkSync: {payload.get('status')} — {directed_cli.terminal_text(payload.get('detail', ''))}")
    return int(payload.get("exit_code", EXIT_FATAL))


def _owner_identity() -> dict[str, Any]:
    """Verifiable active-controller identity recorded at lock ownership."""

    observation = observe_process(os.getpid())
    return {
        "owner_uid": observation.owner_uid,
        "process_start": observation.process_start,
        "executable_realpath": str(observation.executable_realpath),
    }


def _error_payload(command: str, exc: ForksyncError) -> dict[str, Any]:
    if isinstance(exc, SecurityViolation):
        exit_code = EXIT_SECURITY
        status = "security_failure"
    elif isinstance(exc, Hold):
        exit_code = EXIT_HOLD
        status = "hold"
    else:
        exit_code = EXIT_FAILED
        status = "failed"
    return {
        "command": command,
        "status": status,
        "exit_code": exit_code,
        "detail": exc.message,
        "diagnostics": [exc.as_dict()],
    }


def _load_runtime(inputs_path: str, profile_path: str):
    inputs = load_project_inputs(inputs_path)
    profile = load_native_profile(profile_path)
    return inputs, profile


# --- onboard ----------------------------------------------------------------

def cmd_onboard(args: argparse.Namespace) -> int:
    with RepositoryLock.acquire(args.checkout, owner_identity=_owner_identity()) as lock:
        refuse_directed_owner(lock)
        inputs, profile = _load_runtime(args.inputs, args.profile)
        with Store(_state_path(args.state)) as store:
            repository = GitRepository.open(lock.layout.checkout)
            from .projects import onboard_project

            onboarded = onboard_project(
                store,
                lock,
                repository,
                inputs=inputs,
                profile=profile,
                project_id=args.project_id,
                accepted_upstream_commit=args.upstream,
                accepted_fork_commit=args.fork,
            )
            return _emit(
                {
                    "command": "onboard",
                    "status": "onboarded",
                    "exit_code": EXIT_OK,
                    "detail": f"project {onboarded.project_id} registered",
                    "evidence": {
                        "project_id": onboarded.project_id,
                        "accepted_upstream": onboarded.project.accepted_upstream_commit,
                        "accepted_fork": onboarded.project.accepted_fork_commit,
                        "initial_checkpoint": None,
                    },
                },
                as_json=args.json,
            )


# --- run --------------------------------------------------------------------

def _require_cli_checkout_admission(lock, repository, inputs) -> None:
    """Operator inputs, Git repository and lock must name the same checkout."""

    if (
        inputs.resolved_location != repository.checkout
        or lock.layout.checkout != repository.checkout
    ):
        raise SecurityViolation(
            "operator inputs, Git repository and repository lock name different checkouts",
            code="ONBOARDING_CHECKOUT_MISMATCH",
            stage="onboarding",
        )


def _start_native_runtime(inputs, profile) -> tuple[Any, Any]:
    identity = verify_executable(
        inputs.executable.path,
        expected_sha256=inputs.executable.sha256,
        expected_version=inputs.executable.version,
        maintained_roots=(inputs.resolved_location,),
    )
    # A repeated run gets a fresh private instance directory under the approved
    # profile authority; the approved root itself is never reused.
    instance_root = inputs.profile.root / f"instance-{uuid.uuid4().hex[:12]}"
    environment = prepare_native_environment(
        profile, inputs, instance_root=instance_root
    )
    process = NativeProcess.start(
        identity,
        environment=environment.child_environment(),
        work_directory=environment.work_directory,
        log_directory=environment.log_directory / "run",
        limits=inputs.limits,
    )
    return environment, process


def _run(args: argparse.Namespace, *, resume: bool) -> int:
    command = "resume" if resume else "run"
    store = None
    process = None
    launch_record = None
    lock = None
    payload = {}
    interrupt = _Interrupt()
    interrupt.install()
    try:
        lock = RepositoryLock.acquire(
            args.checkout, owner_identity=_owner_identity()
        )
        refuse_directed_owner(lock)
        inputs, profile = _load_runtime(args.inputs, args.profile)
        state_path = _state_path(args.state).resolve()
        store = Store(state_path)
        repository = GitRepository.open(lock.layout.checkout)
        _require_cli_checkout_admission(lock, repository, inputs)
        legacy_directory = lock.lock_path.parent / "legacy-runtime"
        state_record = str(state_path).encode()
        write_once(legacy_directory / "journals" / digest(state_record), state_record)
        launch_record = legacy_directory / f"{uuid.uuid4().hex}.pending"
        write_once(launch_record, canonical({"checkout": str(repository.checkout), "state": str(state_path)}).encode())
        environment, process = _start_native_runtime(inputs, profile)
        process.client.wait_for_model(
            inputs.resolved_location,
            provider_id=profile.provider_id,
            model_id=profile.model_id,
            variant=profile.variant,
            deadline_seconds=inputs.limits.wait_seconds,
        )
        evidence_dir = (
            Path(args.evidence_dir).expanduser() if args.evidence_dir else None
        )
        request = MaintenanceRequest(
            project_id=args.project_id,
            endpoint=args.endpoint,
            target=args.target,
            original_branch=args.branch,
            limits=json.loads(args.limits) if args.limits else {},
            slice_review=args.slice_review,
            resume=resume,
            run_id=args.run_id if resume else None,
            accepted_upstream_commit=args.upstream,
            accepted_fork_commit=args.fork,
            evidence_dir=evidence_dir,
        )
        outcome = maintain(
            store=store,
            lock=lock,
            repository=repository,
            inputs=inputs,
            profile=profile,
            client=process.client,
            request=request,
            interrupt=interrupt,
        )
        payload = {
            "command": command,
            "status": outcome.result,
            "exit_code": _exit_code_for_result(outcome.result),
            "result": outcome.result,
            "detail": outcome.detail,
            "evidence": outcome.evidence,
        }
    except ForksyncError as exc:
        payload = _error_payload(command, exc)
    finally:
        try:
            if process is not None:
                try:
                    process.close_stdin_and_wait()
                    if launch_record is not None:
                        launch_record.unlink()
                except ForksyncError as exc:
                    payload = {
                        **payload,
                        "status": "hold", "result": "hold", "exit_code": EXIT_HOLD,
                        "detail": exc.message,
                        "evidence": {
                            **payload.get("evidence", {}), "shutdown_error": exc.as_dict(),
                        },
                    }
        finally:
            if lock is not None:
                lock.release()
            if store is not None:
                store.close()
            interrupt.restore()
    return _emit(payload, as_json=args.json)


def cmd_run(args: argparse.Namespace) -> int:
    return _run(args, resume=False)


def _exit_code_for_result(result: str) -> int:
    return {
        "target_reached": EXIT_OK,
        "partial": EXIT_PARTIAL,
        "failed": EXIT_FAILED,
        "hold": EXIT_HOLD,
    }.get(result, EXIT_FAILED)


# --- status -----------------------------------------------------------------

def cmd_status(args: argparse.Namespace) -> int:
    store = Store(_state_path(args.state))
    try:
        project = store.get_project(args.project_id)
        checkpoint = store.latest_checkpoint(args.project_id)
        evidence: dict[str, Any] = {
            "project_id": project.project_id,
            "checkout": project.checkout_path,
            "accepted_upstream": project.accepted_upstream_commit,
            "accepted_fork": project.accepted_fork_commit,
            "accepted_checkpoint": None,
            "pending_effect": None,
            "runs": [],
        }
        if checkpoint is not None:
            evidence["accepted_checkpoint"] = {
                "checkpoint_id": checkpoint.checkpoint_id,
                "acceptance_kind": checkpoint.acceptance_kind,
                "upstream_commit": checkpoint.upstream_commit,
                "fork_commit": checkpoint.fork_commit,
                "candidate_commit": checkpoint.candidate_commit,
            }
        pending = store.pending_effect(project_id=args.project_id)
        if pending is not None:
            evidence["pending_effect"] = {
                "operation_id": pending.operation_id,
                "kind": pending.operation_kind,
                "status": pending.status,
            }
        evidence["next_action"] = _next_action(evidence)
        # Report the most recent runs and their attempts/obligations/findings.
        for run in store.runs_for_project(args.project_id)[: args.limit]:
            run_id = run.run_id
            attempts = store.attempts_for_run(run_id)
            run_evidence: dict[str, Any] = {
                "run_id": run.run_id,
                "status": run.status,
                "pinned_target": run.pinned_target_commit,
                "limits": run.limits,
                "consumption": run.consumption,
                "attempts": [],
            }
            for attempt in attempts:
                run_evidence["attempts"].append(
                    {
                        "attempt_id": attempt.attempt_id,
                        "status": attempt.status,
                        "endpoint": attempt.endpoint_commit,
                        "draft_tree": attempt.draft_tree,
                        "last_safe_anchor": attempt.last_safe_provisional_commit,
                        "open_obligations": len(
                            store.open_obligations(attempt.attempt_id)
                        ),
                    }
                )
            run_evidence["open_findings"] = len(store.open_findings(run_id))
            evidence["runs"].append(run_evidence)
        evidence["next_action"] = _next_action(evidence)
        return _emit(
            {
                "command": "status",
                "status": "ok",
                "exit_code": EXIT_OK,
                "detail": f"project {args.project_id} state reported",
                "evidence": evidence,
            },
            as_json=args.json,
        )
    except ForksyncError as exc:
        return _emit(_error_payload("status", exc), as_json=args.json)
    finally:
        store.close()


def _next_action(evidence: dict[str, Any]) -> str:
    pending = evidence.get("pending_effect")
    if pending is not None:
        return f"reconcile pending effect {pending['operation_id']} ({pending['kind']})"
    if evidence.get("accepted_checkpoint") is None:
        return "run onboarding acceptance to accept the imported pair"
    return "no action required; inspect runs for partial or held state"


# --- interrupt --------------------------------------------------------------

def cmd_interrupt(args: argparse.Namespace) -> int:
    """Signal only the verified active controller; never become a writer."""

    owner = RepositoryLock.read_owner_without_lock(args.checkout)
    if owner is None:
        return _emit(
            {
                "command": "interrupt",
                "status": "hold",
                "exit_code": EXIT_HOLD,
                "detail": "no active controller lock owner is recorded",
            },
            as_json=args.json,
        )
    pid = owner.get("pid")
    identity = owner.get("owner_identity") or {}
    try:
        observed = observe_process(int(pid))
    except ForksyncError as exc:
        return _emit(_error_payload("interrupt", exc), as_json=args.json)
    if (
        observed.process_start != identity.get("process_start")
        or observed.owner_uid != identity.get("owner_uid")
    ):
        return _emit(
            {
                "command": "interrupt",
                "status": "security_failure",
                "exit_code": EXIT_SECURITY,
                "detail": "lock owner process identity does not match the recorded owner",
            },
            as_json=args.json,
        )
    try:
        os.kill(int(pid), signal.SIGUSR1)
    except OSError as exc:
        return _emit(
            {
                "command": "interrupt",
                "status": "failed",
                "exit_code": EXIT_FAILED,
                "detail": f"could not signal the active controller: {exc}",
            },
            as_json=args.json,
        )
    return _emit(
        {
            "command": "interrupt",
            "status": "signalled",
            "exit_code": EXIT_OK,
            "detail": f"SIGUSR1 sent to verified active controller pid {pid}. Stop requested, release unverified. Check the foreground result.",
            "evidence": {"pid": pid, "process_start": observed.process_start},
        },
        as_json=args.json,
    )


# --- resume / recover -------------------------------------------------------

def cmd_resume(args: argparse.Namespace) -> int:
    return _run(args, resume=True)


def cmd_recover(args: argparse.Namespace) -> int:
    """Reconcile a pending effect when durable evidence establishes safety."""

    with RepositoryLock.acquire(args.checkout, owner_identity=_owner_identity()) as lock:
        refuse_directed_owner(lock)
        with Store(_state_path(args.state)) as store:
            repository = GitRepository.open(lock.layout.checkout)
            result = recover_run(store=store, lock=lock, repository=repository)
            status = result.get("status", "reconciled")
            return _emit(
                {
                    "command": "recover",
                    "status": status,
                    "exit_code": EXIT_OK,
                    "detail": result.get("detail", status),
                    "evidence": result,
                },
                as_json=args.json,
            )


def check_legacy_effects(lock, path):
    """Check the configured legacy journal without opening it for writes."""
    lock.require_held()
    legacy = lock.lock_path.parent / "legacy-runtime"
    if legacy.is_symlink() or any(legacy.glob("*.pending")):
        raise Hold("a legacy runtime launch lacks a verified shutdown",
                   code="DIRECTED_LEGACY_WRITER", stage="directed", next_action="reconcile the legacy runtime first")
    journals = {path.resolve()}
    journals.update(Path(protected_bytes(pointer).decode()) for pointer in (legacy / "journals").glob("*"))
    for journal in journals:
        if not journal.is_file():
            continue
        with closing(sqlite3.connect(journal.as_uri() + "?mode=ro", uri=True)) as database:
            unresolved = database.execute(
                """SELECT 1 FROM pending_effect JOIN project USING(project_id)
                   WHERE project.checkout_path = ? AND pending_effect.status IN ('intended','started','ambiguous')""",
                (str(lock.layout.checkout),),
            ).fetchone()
        if unresolved:
            raise Hold("legacy maintenance has an unresolved effect in this checkout",
                       code="DIRECTED_LEGACY_EFFECT", stage="directed", next_action="reconcile the legacy effect first")


# --- parser -----------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="forksync")
    sub = parser.add_subparsers(dest="command", required=True)

    def add_json(p: argparse.ArgumentParser) -> None:
        p.add_argument("--json", action="store_true", dest="json_output",
                       help="emit a compact JSON outcome")

    def add_state(p: argparse.ArgumentParser) -> None:
        p.add_argument("--state", dest="state", default=None,
                       help="operational store path (default: FORKSYNC_STATE or user state)")

    def add_checkout(p: argparse.ArgumentParser) -> None:
        p.add_argument("--checkout", required=True, help="authorized checkout path")

    def add_pair(p: argparse.ArgumentParser) -> None:
        p.add_argument("--inputs", required=True, help="project inputs JSON path")
        p.add_argument("--profile", required=True, help="native profile JSON path")
        p.add_argument("--project-id", required=True)
        p.add_argument("--upstream", required=True, help="accepted upstream commit")
        p.add_argument("--fork", required=True, help="accepted fork commit")
        p.add_argument("--branch", default="main", help="original fork branch")

    onboard = sub.add_parser("onboard", help="register a project with frozen authority")
    add_json(onboard)
    add_state(onboard)
    add_checkout(onboard)
    add_pair(onboard)

    run = sub.add_parser("run", help="run directed single-endpoint maintenance")
    add_json(run)
    add_state(run)
    add_checkout(run)
    add_pair(run)
    run.add_argument("--endpoint", required=True, help="selected endpoint commit")
    run.add_argument("--target", default=None, help="optional later ultimate target")
    run.add_argument("--slice-review", action="store_true",
                     help="enable the optional independent slice review")
    run.add_argument("--limits", default=None, help="run limits as a JSON object")
    run.add_argument("--evidence-dir", default=None,
                     help="private directory for native session exports")

    status = sub.add_parser("status", help="show the current checkout's status")
    add_json(status)
    target = status.add_mutually_exclusive_group()
    target.add_argument("--checkout", help="repository checkout (default: current Git checkout root)")
    target.add_argument("--project-id", help="read a legacy project from the operational store")
    add_state(status)
    status.add_argument("--limit", type=int, help="max legacy runs to report (default: 5)")

    interrupt = sub.add_parser("interrupt",
                               help="signal the verified active controller")
    add_json(interrupt)
    add_checkout(interrupt)

    resume = sub.add_parser("resume", help="resume a directed run")
    add_json(resume)
    add_state(resume)
    add_checkout(resume)
    add_pair(resume)
    resume.add_argument("--endpoint", default=None,
                        help="selected endpoint (optional on resume)")
    resume.add_argument("--target", default=None)
    resume.add_argument("--slice-review", action="store_true")
    resume.add_argument("--limits", default=None)
    resume.add_argument("--evidence-dir", default=None)
    resume.add_argument("--run-id", default=None,
                        help="exact active run to resume (default: latest active)")

    recover = sub.add_parser("recover", help="reconcile a pending effect")
    add_json(recover)
    add_state(recover)
    add_checkout(recover)

    directed_cli.register(sub)
    return parser


_COMMANDS = {
    "onboard": cmd_onboard,
    "run": cmd_run,
    "status": cmd_status,
    "interrupt": cmd_interrupt,
    "resume": cmd_resume,
    "recover": cmd_recover,
    "directed": directed_cli.handle,
}


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "status":
        if args.project_id is None:
            if args.state is not None or args.limit is not None:
                parser.error("--state and --limit require --project-id")
            args.command, args.directed_command = "directed", "status"
        elif args.limit is None:
            args.limit = 5
    # Each subcommand defines --json; normalise it for the handlers.
    args.json = getattr(args, "json_output", False)
    handler = _COMMANDS.get(args.command)
    if handler is None:
        print(f"unknown command: {args.command}", file=sys.stderr)
        return EXIT_INVALID_INPUT
    try:
        return handler(args)
    except ForksyncError as exc:
        return _emit(_error_payload(args.command, exc), as_json=args.json)
    except Exception as exc:  # noqa: BLE001 - the CLI must not emit a traceback
        return _emit(
            {
                "command": args.command,
                "status": "fatal",
                "exit_code": EXIT_FATAL,
                "detail": f"{type(exc).__name__}: {exc}",
            },
            as_json=args.json,
        )


if __name__ == "__main__":
    raise SystemExit(main())
