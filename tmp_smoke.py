"""Temporary end-to-end plumbing smoke test for the S3 selection and planning path."""

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, "src")

from forksync.git_engine import GitRepository
from forksync.knowledge import load_maintenance_knowledge
from forksync.project_inputs import Limits
from forksync.assignment_plan import plan_slice_assignments
from forksync.selected_endpoint import select_endpoint
from forksync.store import RepositoryLock, Store
from tests.support.git_fixture import build_merge_fixture
from tests.support.m2_harness import fixture_authority


def write_knowledge(root: Path) -> Path:
    documents = {
        "contract": "# contract\nmaintain the fork's behavior\n",
        "keepers": "# keepers\ncoverage for conflict.txt is required\n",
        "seams": "# seams\nshared module boundaries\n",
    }
    entries = []
    for kind, text in documents.items():
        path = root / f"{kind}.md"
        path.write_text(text, encoding="utf-8")
        entries.append(
            {
                "kind": kind,
                "path": path.name,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
        )
    manifest = root / "knowledge.json"
    manifest.write_text(json.dumps({"documents": entries}), encoding="utf-8")
    return manifest


def main() -> int:
    fixture = build_merge_fixture()
    repository = GitRepository.open(fixture.repository.path)
    lock = RepositoryLock.acquire(fixture.repository.path)
    store = Store(fixture.repository.root / "smoke-state.db")
    try:
        knowledge_root = fixture.repository.root / "knowledge"
        knowledge_root.mkdir()
        manifest = write_knowledge(knowledge_root)
        project = store.register_project(
            lock,
            "prj_smoke",
            accepted_upstream_commit=fixture.base,
            accepted_fork_commit=fixture.fork,
            authority=fixture_authority(),
        )
        run = store.create_run(
            lock,
            repository,
            "run_smoke",
            project_id=project.project_id,
            pinned_target_commit=fixture.target,
            limits={
                "wall_seconds": 600,
                "turns": 8,
                "retries": 2,
                "endpoint_attempts": 1,
                "promotions": 1,
            },
            original_branch="main",
        )
        selection = select_endpoint(
            store,
            lock,
            repository,
            run=run,
            attempt_id="att_smoke",
            endpoint=None,
            limits=Limits(),
        )
        print(
            "feasible:", selection.feasible,
            "conflicts:", selection.conflict_count,
            "changed:", selection.interval_changes,
            "slices:", len(selection.slices),
            "blockers:", selection.blockers,
        )
        plans = plan_slice_assignments(
            selection,
            repository=repository,
            attempt_id="att_smoke",
            fork_commit=run.base_fork_commit,
            knowledge=load_maintenance_knowledge(
                manifest, authorized_root=knowledge_root
            ),
            obligations=(),
            relocations=(),
            limits=Limits(),
        )
        for plan in plans:
            print(
                "plan", plan.version,
                "scope", [path.decode() for path in plan.scope_paths],
                "edit", list(plan.edit_paths),
                "prompt_bytes", len(plan.prompt),
            )
        print("selection evidence bytes:", len(json.dumps(selection.as_evidence())))
        return 0
    finally:
        store.close()
        lock.release()


if __name__ == "__main__":
    raise SystemExit(main())
