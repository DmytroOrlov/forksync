"""Selected-endpoint feasibility and planning (T014).

Stage A assesses the one operator-selected endpoint.  It never discovers or
selects an alternative endpoint, scores routes or applies a fixed commit-count
rule.  The model performs the semantic analysis and may return a reasoned HOLD;
Python verifies the mechanical interval and owns the transition.
"""

from __future__ import annotations

import unittest

from forksync.outcomes import Hold
from forksync.selected_endpoint import (
    build_feasibility_prompt,
    parse_feasibility_response,
    verify_endpoint_interval,
)
from forksync.git_engine import GitRepository
from tests.support.git_fixture import build_merge_fixture


FEASIBLE_RESPONSE = (
    '{"schema_version": "1.0", "verdict": "feasible", '
    '"rationale": "The endpoint replaces the transport owner cleanly; direct '
    'adaptation preserves every keeper.", '
    '"assignments": [{"title": "Adapt the HTTP transport seam", '
    '"edit_paths": ["packages/ai/src/route/transport/http.ts"], '
    '"acceptance_criteria": "Request-local timing is preserved.", '
    '"closure_checks": ["bun run typecheck"]}], "hold": null}'
)

HOLD_RESPONSE = (
    '{"schema_version": "1.0", "verdict": "hold", '
    '"rationale": "The selected endpoint replaces the architecture owner in a '
    'way that cannot be adapted without sacrificing a keeper.", '
    '"assignments": [], '
    '"hold": {"reason": "The endpoint transport rewrite removes the '
    'request-local timing owner.", "evidence": "The diff deletes the timing '
    'seam the keeper protects."}}'
)


class SelectedEndpointParsingTests(unittest.TestCase):
    def test_feasible_response_parses(self) -> None:
        result = parse_feasibility_response(FEASIBLE_RESPONSE)
        self.assertTrue(result["valid"])
        self.assertEqual(result["verdict"], "feasible")
        self.assertEqual(len(result["assignments"]), 1)
        self.assertEqual(
            result["assignments"][0]["edit_paths"],
            ["packages/ai/src/route/transport/http.ts"],
        )

    def test_hold_response_parses_with_rationale(self) -> None:
        result = parse_feasibility_response(HOLD_RESPONSE)
        self.assertTrue(result["valid"])
        self.assertEqual(result["verdict"], "hold")
        self.assertTrue(result["hold"]["reason"])

    def test_malformed_response_is_invalid_not_feasible(self) -> None:
        for text in (
            "not json",
            '{"schema_version": "1.0", "verdict": "feasible"}',
            '{"schema_version": "2.0", "verdict": "feasible", "rationale": "x",'
            ' "assignments": [], "hold": null}',
        ):
            result = parse_feasibility_response(text)
            self.assertFalse(result["valid"])
            self.assertEqual(result["verdict"], "invalid")

    def test_feasible_without_assignments_is_invalid(self) -> None:
        result = parse_feasibility_response(
            '{"schema_version": "1.0", "verdict": "feasible",'
            ' "rationale": "ok", "assignments": [], "hold": null}'
        )
        self.assertFalse(result["valid"])

    def test_duplicate_keys_are_invalid(self) -> None:
        result = parse_feasibility_response(
            '{"schema_version": "1.0", "schema_version": "1.0",'
            ' "verdict": "hold", "rationale": "x", "assignments": [],'
            ' "hold": {"reason": "r", "evidence": "e"}}'
        )
        self.assertFalse(result["valid"])


class SelectedEndpointIntervalTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fixture = build_merge_fixture()
        self.addCleanup(self.fixture.repository.close)
        self.repository = GitRepository.open(self.fixture.repository.path)

    def test_valid_interval_verifies(self) -> None:
        result = verify_endpoint_interval(
            self.repository,
            base_upstream=self.fixture.base,
            endpoint=self.fixture.endpoint,
            target=self.fixture.target,
        )
        self.assertTrue(result["endpoint_strict_descendant"])
        self.assertTrue(result["endpoint_within_target"])

    def test_endpoint_must_be_strict_descendant(self) -> None:
        with self.assertRaises(Hold) as raised:
            verify_endpoint_interval(
                self.repository,
                base_upstream=self.fixture.base,
                endpoint=self.fixture.base,  # not strict
                target=self.fixture.target,
            )
        self.assertEqual(raised.exception.code, "SELECTED_ENDPOINT_NOT_DESCENDANT")

    def test_endpoint_beyond_target_is_rejected(self) -> None:
        with self.assertRaises(Hold) as raised:
            verify_endpoint_interval(
                self.repository,
                base_upstream=self.fixture.base,
                endpoint=self.fixture.target,
                target=self.fixture.endpoint,  # endpoint beyond target
            )
        self.assertEqual(raised.exception.code, "SELECTED_ENDPOINT_BEYOND_TARGET")

    def test_no_alternative_endpoint_selection(self) -> None:
        # Stage A assesses only the supplied endpoint; there is no selector API.
        import forksync.selected_endpoint as module

        self.assertFalse(
            any(
                name.startswith("select")
                for name in dir(module)
                if "endpoint" in name and name != "verify_endpoint_interval"
            )
        )

    def test_evidence_request_only_authorized_commits(self) -> None:
        from forksync.git_evidence import resolve_evidence_request

        # A commit outside the authorized set is rejected.
        with self.assertRaises(ValueError):
            resolve_evidence_request(
                self.repository,
                {"kind": "changed_paths", "other_commit": self.fixture.target},
                allowed_commit=self.fixture.endpoint,
            )
        # An explicitly authorized commit resolves.
        result = resolve_evidence_request(
            self.repository,
            {"kind": "changed_paths", "other_commit": self.fixture.target},
            allowed_commit=self.fixture.endpoint,
            allowed_commits={self.fixture.endpoint, self.fixture.target},
        )
        self.assertIn("changed", result)
        # Symbolic refs are not accepted as authorized commit identities.
        with self.assertRaises(ValueError):
            resolve_evidence_request(
                self.repository,
                {"kind": "read_source", "commit": "HEAD", "path": "conflict.txt"},
                allowed_commit=self.fixture.endpoint,
            )


class FeasibilityPromptTests(unittest.TestCase):
    def test_prompt_binds_exact_endpoint_and_evidence(self) -> None:
        from forksync import git_evidence
        from forksync.git_engine import DraftResult

        fixture = build_merge_fixture()
        self.addCleanup(fixture.repository.close)
        repository = GitRepository.open(fixture.repository.path)
        draft = DraftResult(
            result_tree=repository.tree_of(fixture.endpoint),
            exit_code=0,
            stages=(),
            messages=(),
        )
        evidence = git_evidence.build_feasibility_evidence(
            repository,
            accepted_upstream=fixture.base,
            accepted_fork=fixture.fork,
            selected_endpoint=fixture.endpoint,
            ultimate_target=fixture.target,
            draft=draft,
            knowledge_sections={"contract": "c", "keepers": "k", "seams": "s"},
        )
        prompt = build_feasibility_prompt(
            feasibility_evidence=evidence,
            accepted_upstream=fixture.base,
            accepted_fork=fixture.fork,
            selected_endpoint=fixture.endpoint,
            ultimate_target=fixture.target,
        )
        self.assertIn(fixture.endpoint, prompt)
        self.assertIn("feasible", prompt)
        self.assertIn("hold", prompt)


if __name__ == "__main__":
    unittest.main()
