"""Command-line surface for one protected ForkSync project (T019).

Four verbs, one shared authorization path.  Every verb re-derives identity from
the approved inputs and the durable store, so ``status`` can be trusted without
a running controller and ``recover`` can be run by an operator after a crash.

Exit codes are part of the contract the operator reads:

    0  acceptance advanced, or the requested state was confirmed
    1  the product held or rejected, with the reason and next action printed
    2  the run was interrupted, and durable state says how to resume
    3  nothing can proceed: an approval or an invariant is missing
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

from .maintenance import (
    RunRequest,
    run_maintenance,
    recover_run,
    status_document,
)
from .outcomes import ForksyncError, Hold, SecurityViolation
from .project_inputs import ProjectInputs, load_project_inputs
from .store import Store

DEFAULT_STORE_ROOT = Path.home() / ".forksync"


@dataclass(frozen=True)
class ProductPaths:
    """Where one project's durable product state lives.

    The database and evidence live outside the maintained repository, so a run
    cannot leave product artifacts inside the checkout it protects.
    """

    project_id: str
    store_root: Path

    def store_path(self) -> Path:
        return self.store_root / f"{self.project_id}.db"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="forksync",
        description="directed maintenance of one fork against one upstream endpoint",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (
        ("run", "maintain one endpoint, accepting a supplied pair when asked"),
        ("resume", "continue an interrupted attempt from durable state"),
        ("status", "report durable state, budget use and the acceptance gate"),
        ("recover", "reconcile an unresolved durable effect without spending a turn"),
    ):
        sub = subparsers.add_parser(name, help=help_text)
        sub.add_argument("--project", required=True, help="durable project identity")
        sub.add_argument(
            "--inputs",
            required=True,
            help="approved ProjectInputs document (authority for this project)",
        )
        sub.add_argument(
            "--store-root",
            type=Path,
            default=DEFAULT_STORE_ROOT,
            help="product-owned directory for the durable store",
        )
        if name in {"run", "resume"}:
            sub.add_argument(
                "--branch",
                required=True,
                help="the original fork branch the checkout is on",
            )
            sub.add_argument(
                "--upstream",
                help="accepted upstream commit of a supplied imported pair",
            )
            sub.add_argument(
                "--fork",
                help="accepted fork commit of a supplied imported pair",
            )
            sub.add_argument("--target", help="pinned ultimate upstream target")
            sub.add_argument("--endpoint", help="pinned intermediate upstream endpoint")
            sub.add_argument(
                "--initial-endpoint",
                help="upstream parent to accept when the import is ambiguous",
            )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = build_parser().parse_args(list(argv) if argv is not None else None)
    inputs = load_project_inputs(Path(arguments.inputs))
    paths = ProductPaths(
        project_id=arguments.project,
        store_root=arguments.store_root.expanduser(),
    )
    try:
        if arguments.command == "status":
            document = status_document(
                inputs=inputs,
                project_id=arguments.project,
                store_path=paths.store_path(),
            )
            return _emit(document, accepted=False)
        if arguments.command == "recover":
            result = recover_run(
                inputs=inputs,
                project_id=arguments.project,
                store_path=paths.store_path(),
            )
            return _emit(result.as_document(), accepted=result.status == "recovered")
        request = RunRequest(
            project_id=arguments.project,
            original_branch=arguments.branch,
            accepted_upstream=getattr(arguments, "upstream", None),
            accepted_fork=getattr(arguments, "fork", None),
            pinned_target=getattr(arguments, "target", None),
            endpoint=getattr(arguments, "endpoint", None),
            initial_endpoint=getattr(arguments, "initial_endpoint", None),
        )
        result = run_maintenance(
            inputs=inputs,
            request=request,
            store_path=paths.store_path(),
        )
    except ForksyncError as failure:
        return _emit(
            {
                "status": "blocked",
                "reason": f"{failure.code}: {failure.message}",
                "next_action": getattr(failure, "next_action", None),
            },
            accepted=False,
            exit_code=3,
        )
    except KeyboardInterrupt:
        return _emit(
            {
                "status": "interrupted",
                "reason": "interrupted outside a protected turn",
                "next_action": "run recover, then resume the attempt",
            },
            accepted=False,
            exit_code=2,
        )
    return _emit(
        result.as_document(),
        accepted=result.status == "accepted",
        exit_code=(
            0
            if result.status == "accepted"
            else 2
            if result.status == "interrupted"
            else 1
        ),
    )


def _emit(document: dict[str, Any], *, accepted: bool, exit_code: int | None = None) -> int:
    """Print one machine-readable document and choose the exit code.

    The document is the whole report: an operator piping this into a script
    must not have to parse prose to learn what happened, and the reason and
    next action are always present when the answer is not "accepted".
    """

    json.dump(document, sys.stdout, sort_keys=True, indent=2)
    sys.stdout.write("\n")
    if exit_code is None:
        return 0 if accepted else 1
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
