"""Temporary probe: the exact net-delta classification of the S3 fixture."""

import sys

sys.path.insert(0, "src")

from forksync.git_engine import GitRepository, OperationAuthority, RepositoryLock
from tests.support.git_fixture import build_imported_pair_fixture

fixture = build_imported_pair_fixture()
repository = GitRepository.open(fixture.repository.path)
lock = RepositoryLock.acquire(fixture.repository.path)
authority = OperationAuthority(
    project_id="prj_probe",
    run_id="run_probe",
    attempt_id="att_probe",
    checkout=fixture.repository.path,
    accepted_upstream=fixture.upstream_base,
    accepted_fork=fixture.imported_fork,
    selected_endpoint=fixture.imported_upstream,
    ultimate_target=fixture.target,
    original_branch="main",
    original_head=fixture.imported_fork,
    expected_branch="main",
    expected_head=fixture.imported_fork,
)
draft = repository.prepare_draft(lock, authority)
print("exit", draft.exit_code, "conflicts", len(draft.conflicts))
for change in draft.changes:
    print(
        "change",
        change.kind,
        (change.old_path and change.old_path[:40]),
        "->",
        (change.new_path and change.new_path[:40]),
    )
for conflict in draft.conflicts:
    print("conflict", conflict.path)
