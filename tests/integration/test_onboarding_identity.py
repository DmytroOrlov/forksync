"""Onboarding identity and frozen acceptance authority (T013).

Onboarding verifies the accepted pair, the exact approved knowledge bytes and
the native profile, then freezes the acceptance authority.  A supplied hash,
ref or model PASS alone never establishes a project, and a candidate cannot
weaken the frozen identity.
"""

from __future__ import annotations

import unittest
from pathlib import Path

from forksync.outcomes import Hold, SecurityViolation
from forksync.projects import build_frozen_authority, onboard_project, verify_accepted_pair
from forksync.git_engine import GitRepository
from forksync.store import RepositoryLock, Store
from tests.support.git_fixture import build_merge_fixture
from tests.support.s3_native import (
    CONTRACT_TEXT,
    build_inputs,
    build_profile,
    write_knowledge,
)


class OnboardingIdentityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fixture = build_merge_fixture()
        self.addCleanup(self.fixture.repository.close)
        self.checkout = self.fixture.repository.path
        self.store_path = self.fixture.repository.root / "onboard-state.db"
        self.lock = RepositoryLock.acquire(self.checkout)
        self.addCleanup(self.lock.release)
        self.repository = GitRepository.open(self.checkout)
        self.store = Store(self.store_path)
        self.addCleanup(self.store.close)
        self.manifest, self.identities = write_knowledge(self.fixture.repository.root / "knowledge")
        self.profile = build_profile()
        self.inputs = build_inputs(
            checkout=self.checkout,
            profile=self.profile,
            manifest=self.manifest,
            executable_path=Path("/opt/fake/opencode"),
            executable_sha256="e" * 64,
            executable_version="0.0.0-test",
            profile_root=self.fixture.repository.root / "native",
        )

    def _onboard(self, project_id="prj_s3"):
        return onboard_project(
            self.store,
            self.lock,
            self.repository,
            inputs=self.inputs,
            profile=self.profile,
            project_id=project_id,
            accepted_upstream_commit=self.fixture.base,
            accepted_fork_commit=self.fixture.fork,
        )

    def test_onboarding_freezes_knowledge_and_profile_authority(self) -> None:
        onboarded = self._onboard()
        authority = onboarded.authority
        self.assertEqual(authority.contract_sha256, self.identities["contract"])
        self.assertEqual(authority.keepers_sha256, self.identities["keepers"])
        self.assertEqual(authority.seams_sha256, self.identities["seams"])
        self.assertEqual(authority.constitution_version, "2.0.0")
        # The profile identity binds the selected executable and native route.
        self.assertEqual(
            authority.profile_identity["executable_sha256"], "e" * 64
        )
        self.assertEqual(authority.profile_identity["model"], "script-model")
        self.assertEqual(authority.profile_identity["route"], self.profile.route)
        # The project is registered with the exact accepted pair.
        project = self.store.get_project("prj_s3")
        self.assertEqual(project.accepted_upstream_commit, self.fixture.base)
        self.assertEqual(project.accepted_fork_commit, self.fixture.fork)

    def test_onboarding_rejects_unrelated_pair(self) -> None:
        # The fork must have absorbed the accepted upstream; an unrelated commit
        # fails closed rather than being silently repaired.
        with self.assertRaises((Hold, SecurityViolation)):
            onboard_project(
                self.store,
                self.lock,
                self.repository,
                inputs=self.inputs,
                profile=self.profile,
                project_id="prj_bad",
                accepted_upstream_commit=self.fixture.target,
                accepted_fork_commit=self.fixture.fork,
            )

    def test_onboarding_rejects_changed_knowledge(self) -> None:
        # Tampering with a knowledge document after the manifest was written
        # fails closed: the exact approved bytes are required.
        (self.manifest.parent / "contract.md").write_text("# Tampered\n", encoding="utf-8")
        with self.assertRaises(Hold) as raised:
            self._onboard()
        self.assertEqual(raised.exception.code, "ONBOARDING_KNOWLEDGE_UNVERIFIED")

    def test_onboarding_rejects_document_symlink_into_checkout(self) -> None:
        document = self.manifest.parent / "contract.md"
        inside = self.checkout / "contract.md"
        inside.write_bytes(document.read_bytes())
        document.unlink()
        document.symlink_to(inside)
        with self.assertRaises(Hold) as raised:
            self._onboard()
        self.assertEqual(raised.exception.code, "ONBOARDING_KNOWLEDGE_UNVERIFIED")

    def test_onboarding_rejects_checkout_mismatch(self) -> None:
        # Reproduced authority defect: repository A must not be registered using
        # approved inputs and knowledge from an unrelated repository B.
        other = build_merge_fixture()
        self.addCleanup(other.repository.close)
        other_manifest, _ = write_knowledge(other.repository.path)
        other_inputs = build_inputs(
            checkout=other.repository.path,
            profile=self.profile,
            manifest=other_manifest,
            executable_path=Path("/opt/fake/opencode"),
            executable_sha256="e" * 64,
            executable_version="0.0.0-test",
            profile_root=other.repository.root / "native",
        )
        with self.assertRaises(SecurityViolation) as raised:
            onboard_project(
                self.store,
                self.lock,
                self.repository,
                inputs=other_inputs,
                profile=self.profile,
                project_id="prj_cross_checkout",
                accepted_upstream_commit=self.fixture.base,
                accepted_fork_commit=self.fixture.fork,
            )
        self.assertEqual(raised.exception.code, "ONBOARDING_CHECKOUT_MISMATCH")
        self.assertIsNone(self.store._project_or_none("prj_cross_checkout"))

    def test_onboarding_rejects_unverified_validation_document(self) -> None:
        # Reproduced authority defect: a claimed validation-document digest is
        # not authority when the file does not exist.
        inputs = build_inputs(
            checkout=self.checkout,
            profile=self.profile,
            manifest=self.manifest,
            executable_path=Path("/opt/fake/opencode"),
            executable_sha256="e" * 64,
            executable_version="0.0.0-test",
            profile_root=self.fixture.repository.root / "native-unverified",
            validation_documents={"missing-validation.md": "a" * 64},
        )
        with self.assertRaises(SecurityViolation) as raised:
            onboard_project(
                self.store,
                self.lock,
                self.repository,
                inputs=inputs,
                profile=self.profile,
                project_id="prj_missing_doc",
                accepted_upstream_commit=self.fixture.base,
                accepted_fork_commit=self.fixture.fork,
            )
        self.assertEqual(raised.exception.code, "VALIDATION_DOCUMENT_UNAVAILABLE")
        self.assertIsNone(self.store._project_or_none("prj_missing_doc"))

    def test_onboarding_rejects_changed_validation_document(self) -> None:
        import hashlib

        document = self.checkout / "validation-input.txt"
        document.write_text("approved bytes\n", encoding="utf-8")
        digest = hashlib.sha256(document.read_bytes()).hexdigest()
        inputs = build_inputs(
            checkout=self.checkout,
            profile=self.profile,
            manifest=self.manifest,
            executable_path=Path("/opt/fake/opencode"),
            executable_sha256="e" * 64,
            executable_version="0.0.0-test",
            profile_root=self.fixture.repository.root / "native-changed",
            validation_documents={"validation-input.txt": digest},
        )
        document.write_text("tampered bytes\n", encoding="utf-8")
        with self.assertRaises(SecurityViolation) as raised:
            onboard_project(
                self.store,
                self.lock,
                self.repository,
                inputs=inputs,
                profile=self.profile,
                project_id="prj_changed_doc",
                accepted_upstream_commit=self.fixture.base,
                accepted_fork_commit=self.fixture.fork,
            )
        self.assertEqual(
            raised.exception.code, "VALIDATION_DOCUMENT_IDENTITY_MISMATCH"
        )

    def test_onboarding_rejects_profile_mismatch(self) -> None:
        # A profile that does not match the operator inputs is not authorized.
        other = build_profile()
        object.__setattr__(other, "model_id", "different-model")
        with self.assertRaises(SecurityViolation):
            onboard_project(
                self.store,
                self.lock,
                self.repository,
                inputs=self.inputs,
                profile=other,
                project_id="prj_mismatch",
                accepted_upstream_commit=self.fixture.base,
                accepted_fork_commit=self.fixture.fork,
            )

    def test_verify_accepted_pair_requires_strict_ancestry(self) -> None:
        pair = verify_accepted_pair(
            self.repository,
            accepted_upstream_commit=self.fixture.base,
            accepted_fork_commit=self.fixture.fork,
        )
        self.assertEqual(pair["accepted_upstream"], self.fixture.base)
        self.assertEqual(pair["accepted_fork"], self.fixture.fork)
        with self.assertRaises(SecurityViolation):
            verify_accepted_pair(
                self.repository,
                accepted_upstream_commit=self.fixture.fork,
                accepted_fork_commit=self.fixture.fork,
            )


if __name__ == "__main__":
    unittest.main()
