"""Fresh read-only review of one exact candidate, by an independent session.

Review runs in a new review-role session with no edit permissions, sees only
controller-supplied mechanical evidence for the exact candidate or one completed
assignment scope, and must answer in a structured verdict.  The reviewer's own
session identity is recorded so the store can prove the reviewer was not one of
the implementers.  A model claim without that binding is not review evidence.
"""

from __future__ import annotations

import json
from typing import Any, Mapping, Sequence

from . import git_evidence
from .git_engine import GitRepository
from .outcomes import Hold, ProtocolViolation, SecurityViolation
from .native_turns import NativeTurns
from .store import RepositoryLock, Store

REVIEW_ASSIGNMENT_LIMIT: int = 4_096


def parse_review(text: str) -> dict[str, Any]:
    """Accept one structured verdict, not prose that happens to sound positive.

    A single outer Markdown fence is tolerated because models commonly add it;
    duplicate JSON keys are rejected because the later value would silently
    replace the earlier claim.
    """

    def reject_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ProtocolViolation(
                    f"duplicate review field: {key}",
                    code="REVIEW_DUPLICATE_FIELD",
                    stage="review",
                )
            result[key] = value
        return result

    body = text.strip()
    lines = body.splitlines()
    if (
        len(lines) >= 3
        and lines[0].strip() in {"```json", "```"}
        and lines[-1].strip() == "```"
    ):
        body = "\n".join(lines[1:-1])
    try:
        payload = json.loads(body, object_pairs_hook=reject_duplicates)
    except (json.JSONDecodeError, TypeError) as exc:
        raise ProtocolViolation(
            "review verdict is not structured JSON",
            code="REVIEW_VERDICT_UNPARSEABLE",
            stage="review",
        ) from exc
    if not isinstance(payload, dict):
        raise ProtocolViolation(
            "review verdict must be a JSON object",
            code="REVIEW_VERDICT_MALFORMED",
            stage="review",
        )
    if "verdict" not in payload:
        raise ProtocolViolation(
            "review verdict is missing the verdict field",
            code="REVIEW_VERDICT_MISSING",
            stage="review",
        )
    if payload["verdict"] not in {"pass", "findings"}:
        raise ProtocolViolation(
            f"unsupported review verdict: {payload['verdict']!r}",
            code="REVIEW_VERDICT_UNSUPPORTED",
            stage="review",
        )
    findings = payload.get("findings", [])
    if not isinstance(findings, list):
        raise ProtocolViolation(
            "review findings must be a list",
            code="REVIEW_FINDINGS_MALFORMED",
            stage="review",
        )
    for finding in findings:
        if not isinstance(finding, dict):
            raise ProtocolViolation(
                "each review finding must be an object",
                code="REVIEW_FINDING_MALFORMED",
                stage="review",
            )
        for field in ("obligation", "location", "evidence", "impact"):
            if not isinstance(finding.get(field), str) or not finding.get(field):
                raise ProtocolViolation(
                    f"review finding is missing the {field} field",
                    code="REVIEW_FINDING_INCOMPLETE",
                    stage="review",
                )
    return payload


class Reviewer:
    """One controller-side reviewer driving fresh read-only sessions."""

    def __init__(
        self,
        *,
        store: Store,
        turns: NativeTurns,
        lock: RepositoryLock,
        repository: GitRepository,
        attempt_id: str,
        run_id: str,
    ) -> None:
        self.store = store
        self.turns = turns
        self.lock = lock
        self.repository = repository
        self.attempt_id = attempt_id
        self.run_id = run_id

    def implementer_session_ids(self) -> tuple[str, ...]:
        """Sessions that actually wrote provisional work in this attempt."""

        saved_assignments = {
            row["assignment_id"]
            for row in self.store.attempt_assignments(self.attempt_id)
            if row["status"] == "saved"
        }
        return tuple(
            turn["session_id"]
            for turn in self.store.attempt_native_turns(self.attempt_id)
            if turn["assignment_id"] in saved_assignments
        )

    def review(
        self,
        *,
        review_assignment_id: str,
        request: str,
        scope_paths: Sequence[bytes],
        wait_seconds: float,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        """Run one fresh review turn and return its verdict and evidence.

        A new session is created for every review, so an implementation session
        can never be re-used as its own reviewer.  The review's durable scope is
        the exact paths under review, keeping the read-only assignment inside
        the same scope discipline as an implementation assignment.
        """

        authorized = self.turns.authorize("review")
        session = self.turns.open_session(authorized)
        self.store.record_assignment(
            self.lock,
            review_assignment_id,
            attempt_id=self.attempt_id,
            scope_paths=tuple(scope_paths),
            acceptance_criteria={"review_scope": "read-only verdict"},
        )
        request_hash = f"rev-{review_assignment_id}"
        effect, intent = self.turns.begin(
            attempt_id=self.attempt_id,
            assignment_id=review_assignment_id,
            session_id=session.session_id,
            role="review",
            text=request,
            request_hash=request_hash,
        )
        observation = self.turns.dispatch_and_observe(
            effect=effect,
            intent=intent,
            authorized=authorized,
            text=request,
            wait_seconds=wait_seconds,
        )
        payload = parse_review(observation.assistant_text)
        self.store.conclude_read_only_assignment(
            self.lock, review_assignment_id, status="reviewed"
        )
        evidence = {
            "reviewer_session_id": session.session_id,
            "review_assignment_id": review_assignment_id,
            "turn_id": intent.attempt_id,
            "idle_message_id": observation.idle_message_id,
            "assistant_message_ids": list(observation.assistant_message_ids),
            "verdict": payload["verdict"],
            "findings": payload.get("findings", []),
        }
        return payload, evidence

    def record_candidate_review(
        self,
        *,
        candidate_id: str,
        review_assignment_id: str,
        scope_paths: Sequence[bytes],
        request: str,
        wait_seconds: float,
    ) -> dict[str, Any]:
        """Bind the independent final review to the exact candidate.

        The reviewer's session and the implementation sessions are both recorded
        so the store can reject a reviewer that is one of the implementers.
        """

        payload, evidence = self.review(
            review_assignment_id=review_assignment_id,
            scope_paths=scope_paths,
            request=request,
            wait_seconds=wait_seconds,
        )
        candidate = self.store.get_candidate(candidate_id)
        implementers = self.implementer_session_ids()
        if evidence["reviewer_session_id"] in implementers:
            raise SecurityViolation(
                "review was performed by an implementation session",
                code="REVIEW_CONTEXT_NOT_INDEPENDENT",
                stage="review",
            )
        durable = {
            "candidate_commit": candidate.commit_id,
            "candidate_tree": candidate.tree_id,
            "status": (
                "accepted" if payload["verdict"] == "pass" else "findings"
            ),
            "reviewer_session_id": evidence["reviewer_session_id"],
            "implementer_session_ids": list(implementers),
            "review_assignment_id": review_assignment_id,
            "review_turn_id": evidence["turn_id"],
            "idle_message_id": evidence["idle_message_id"],
            "findings": evidence["findings"],
        }
        return {
            "candidate_id": candidate_id,
            "review": self.store.record_review_evidence(
                self.lock, candidate_id, durable
            ).review,
        }

    def record_findings(
        self, *, run_id: str, review_assignment_id: str, findings: Sequence[Mapping[str, Any]], candidate_commit: str
    ) -> tuple[str, ...]:
        """Open one durable finding per reported review finding.

        Open findings block promotion, so an unresolved review finding cannot be
        walked past on the way to acceptance.
        """

        opened: list[str] = []
        for finding in findings:
            opened.append(
                self.store.record_finding(
                    self.lock,
                    run_id,
                    kind="review_finding",
                    message=f"{finding['obligation']}: {finding['impact']}",
                    evidence={
                        "review_assignment_id": review_assignment_id,
                        "candidate_commit": candidate_commit,
                        "location": finding["location"],
                        "evidence": finding["evidence"],
                        "impact": finding["impact"],
                        "closure_criterion": finding.get("closure_criterion", ""),
                    },
                    attempt_id=self.attempt_id,
                )
            )
        return tuple(opened)

    def review_request(
        self,
        *,
        candidate_commit: str,
        endpoint_commit: str,
        scope_paths: Sequence[bytes] = (),
        keeper_paths: Sequence[str] = (),
        instructions: str,
    ) -> str:
        """Build the bounded read-only review request for one exact candidate."""

        delta = git_evidence.delta_inventory(
            self.repository, endpoint_commit, candidate_commit
        )
        delta_lines = [
            f"{entry['kind']} {entry['path']}"
            + (f" <- {entry['previous_path']}" if entry["previous_path"] else "")
            for entry in delta[:REVIEW_ASSIGNMENT_LIMIT]
        ]
        scope = [
            path.decode("utf-8", "backslashreplace") for path in scope_paths
        ]
        sections = [
            "ForkSync independent read-only review.",
            f"candidate={candidate_commit} endpoint={endpoint_commit}",
            f"delta paths={len(delta)}",
            f"review scope: {', '.join(scope) or 'the whole candidate delta'}",
            f"keeper obligations: {', '.join(keeper_paths) or 'none named'}",
            instructions,
            "Reply with exactly one JSON object: "
            '{"verdict": "pass" | "findings", "findings": [{"obligation": "...", '
            '"location": "...", "evidence": "...", "impact": "..."}]}',
        ]
        sections.extend(delta_lines)
        payload = "\n".join(sections)
        if len(payload.encode("utf-8")) > 24 * 1024:
            raise Hold(
                "review request exceeds its byte bound; narrow the reviewed scope",
                code="REVIEW_REQUEST_TOO_LARGE",
                stage="review",
                next_action="review the completed scope instead of the whole draft",
            )
        return payload
