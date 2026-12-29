"""Small fixture harness shared by the M2 integration scenarios."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from forksync.git_engine import GitRepository
from forksync.store import (
    FrozenAuthority,
    accepted_ref_for,
    QuiescenceEvidence,
    RepositoryLock,
    Store,
)
from tests.support.git_fixture import MergeFixture, build_merge_fixture


def fixture_authority() -> FrozenAuthority:
    return FrozenAuthority(
        contract_sha256="a" * 64,
        keepers_sha256="b" * 64,
        seams_sha256="c" * 64,
        profile_identity={
            "name": "fixture-profile",
            "provider": "fixture",
            "model": "fixture-model",
            "variant": "fixture-variant",
        },
        constitution_version="2.0.0",
        validation_authority={"commands": [["python3", "-m", "unittest"]]},
    )


class M2Harness:
    def __init__(self, testcase: Any, *, prefix: str) -> None:
        self.fixture: MergeFixture = build_merge_fixture()
        self.store_path = self.fixture.repository.root / f"{prefix}-state.db"
        self.lock = RepositoryLock.acquire(self.fixture.repository.path)
        self.repository = GitRepository.open(self.fixture.repository.path)
        self.store = Store(self.store_path)
        self.project = self.store.register_project(
            self.lock,
            "prj_m2",
            accepted_upstream_commit=self.fixture.base,
            accepted_fork_commit=self.fixture.fork,
            authority=fixture_authority(),
        )
        self.run = self.store.create_run(
            self.lock,
            self.repository,
            "run_m2",
            project_id=self.project.project_id,
            pinned_target_commit=self.fixture.target,
            limits={"wall_seconds": 7200, "turns": 20, "retries": 4},
            original_branch="main",
        )
        self.attempt = self.store.start_endpoint_attempt(
            self.lock,
            self.repository,
            "att_m2",
            run_id=self.run.run_id,
            endpoint_commit=self.fixture.endpoint,
        )
        testcase.addCleanup(self.close)

    def close(self) -> None:
        try:
            self.store.close()
        finally:
            try:
                self.lock.release()
            finally:
                self.fixture.repository.close()

    def restart(self) -> None:
        self.store.close()
        self.lock.release()
        self.lock = RepositoryLock.acquire(self.fixture.repository.path)
        self.store = Store(self.store_path)

    def prepare_draft(self) -> Any:
        return self.store.prepare_draft(
            self.lock, self.repository, self.attempt.attempt_id
        )

    def activate(self) -> Any:
        return self.store.activate_integration_branch(
            self.lock, self.repository, self.attempt.attempt_id
        )

    def assignment(
        self, assignment_id: str, *paths: bytes
    ) -> None:
        self.store.record_assignment(
            self.lock,
            assignment_id,
            attempt_id=self.attempt.attempt_id,
            scope_paths=paths,
        )

    def save(self, assignment_id: str) -> Any:
        return self.store.save_assignment(
            self.lock,
            self.repository,
            self.attempt.attempt_id,
            assignment_id=assignment_id,
            quiescence=QuiescenceEvidence.synthetic_fixture(
                "synthetic M2 assignment, no native model turn executed"
            ),
        )

    def candidate(self, candidate_id: str) -> Any:
        return self.store.create_final_candidate(
            self.lock,
            self.repository,
            self.attempt.attempt_id,
            candidate_id=candidate_id,
        )

    def resolve_all_obligations(self) -> None:
        for obligation in self.store.open_obligations(self.attempt.attempt_id):
            self.store.resolve_obligation(
                self.lock,
                obligation["obligation_id"],
                disposition="fixture verified disposition",
                evidence={"fixture": True},
            )

    def accept_evidence(
        self,
        candidate: Any,
        *,
        validation: bool = True,
        review: bool = True,
    ) -> None:
        if validation:
            self.store.record_validation_evidence(
                self.lock,
                candidate.candidate_id,
                {
                    "candidate_commit": candidate.commit_id,
                    "status": "succeeded",
                    "commands": [["python3", "-m", "unittest"]],
                },
            )
        if review:
            self.store.record_review_evidence(
                self.lock,
                candidate.candidate_id,
                {
                    "candidate_commit": candidate.commit_id,
                    "status": "accepted",
                    "reviewer_session_id": "ses_fixture_reviewer",
                    "implementer_session_ids": ["ses_fixture_implementer"],
                },
            )

    def progress_to_candidate(self, *, candidate_id: str = "cand_m2") -> Any:
        self.prepare_draft()
        self.activate()
        self.assignment("asn_m2", b"conflict.txt")
        self.fixture.repository.write("conflict.txt", b"resolved conflict\n")
        self.save("asn_m2")
        return self.candidate(candidate_id)

    @property
    def accepted_ref(self) -> str:
        return accepted_ref_for(self.project.project_id)
