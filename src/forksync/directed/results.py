"""Controller invocation, agent-visible inputs and current-turn result envelopes."""

import os
from pathlib import Path
import re
from uuid import uuid4

from .config import LOCATOR, shape, string, strings
from .state import canonical, digest, hold, identity, protected_bytes, read_evidence, unique_json
from .validation import applicable_references

IMPLEMENT = {
    "schema_version": "forksync-implement-result/1", "status": "ready_for_acceptance|continue|hold",
    "summary": "non-empty", "remaining_obligations": [], "findings_addressed": [],
    "blockers": [], "knowledge_proposals": {},
}
ACCEPT = {
    "schema_version": "forksync-accept-result/1", "verdict": "pass|findings|hold",
    "purpose": "echo dispatched purpose", "candidate_commit": "echo exact candidate",
    "candidate_tree": "echo exact tree", "scope": "echo entire dispatched scope", "findings": [{
        "id": "F1", "requirement": "...", "owner": "...", "evidence": "...", "required_outcome": "...",
        "decisive_verification": "...", "blocking": True,
    }], "missing_evidence": [], "resolved_finding_ids": [], "validation_dispositions": [{
        "receipt_id": "...", "observation_id": "...", "kind": "inherited_preexisting",
        "reference_receipt_id": "...", "reference_observation_id": "...",
    }], "coverage_dispositions": [{
        "receipt_id": "...", "coverage_id": "...", "command_id": "...",
        "replacement": {"file": "...", "name": "..."}, "assessment": "equivalent or stronger decisive coverage",
    }], "knowledge_proposals": {},
}


def parse_result(text, invocation, open_ids, *, blocking_ids=None):
    try:
        fences = re.finditer(r"(?ms)^\x60\x60\x60(json)?[ \t]*\n(.*?)^\x60\x60\x60[ \t]*(?=\n|$)", text)
        matches = [match for match in fences if match[1] or match[2].lstrip().startswith("{")]
        if len(matches) != 1 or text[matches[0].end():].strip():
            raise ValueError("one terminal fenced JSON result is required")
        value = unique_json(matches[0][2])
        role = invocation["role"]
        schema = IMPLEMENT if role == "implement" else ACCEPT
        # Previously recorded complete envelopes remain usable when there is no coverage change.
        if role == "accept":
            value.setdefault("coverage_dispositions", [])
        shape(value, " ".join(schema))
        if value["schema_version"] != schema["schema_version"]:
            raise ValueError("result schema version differs")
        proposals = shape(value["knowledge_proposals"], "", "keepers seams")
        for proposal in proposals.values():
            string(proposal)
        if role == "implement":
            string(value["summary"])
            strings(value["remaining_obligations"])
            strings(value["blockers"])
            addressed = set(strings(value["findings_addressed"]))
            if not addressed <= open_ids:
                raise ValueError("implementation cites unknown findings")
            if value["status"] == "hold" and value["blockers"]:
                return value
            if value["status"] == "continue":
                return value
            if (value["status"] != "ready_for_acceptance" or value["remaining_obligations"]
                    or value["blockers"] or (open_ids if blocking_ids is None else blocking_ids) - addressed):
                raise ValueError("implementation did not satisfy readiness requirements")
        else:
            candidate = invocation["candidate"]
            if value["purpose"] != invocation["purpose"]:
                hold("DIRECTED_REVIEW_PURPOSE", "review purpose differs from the controller dispatch")
            if (value["scope"] != invocation["scope"] or value["candidate_commit"] != candidate["commit"]
                    or value["candidate_tree"] != candidate["tree"]):
                hold("DIRECTED_REVIEW_STALE", "review source or scope differs from the controller dispatch")
            strings(value["missing_evidence"])
            if not set(strings(value["resolved_finding_ids"])) <= open_ids:
                raise ValueError("review cites unknown findings")
            if not all(isinstance(value[key], list) for key in ("findings", "validation_dispositions", "coverage_dispositions")):
                raise ValueError("review inventories must be lists")
            ids = set()
            blocking = False
            for finding in value["findings"]:
                shape(finding, "id requirement owner evidence required_outcome decisive_verification blocking")
                for key in finding.keys() - {"blocking"}:
                    string(finding[key])
                if finding["id"] in ids or type(finding["blocking"]) is not bool:
                    raise ValueError("duplicate or malformed finding")
                ids.add(finding["id"])
                blocking |= finding["blocking"]
            if value["verdict"] not in {"pass", "findings", "hold"}:
                raise ValueError("unknown review verdict")
            if value["verdict"] == "findings" and not blocking:
                raise ValueError("FINDINGS requires an actionable blocking finding")
            if value["verdict"] == "pass" and (blocking or value["missing_evidence"]):
                raise ValueError("PASS has missing material evidence or blocking findings")
        return value
    except (ValueError, TypeError, KeyError) as exc:
        hold("DIRECTED_RESULT_INCOMPLETE", str(exc))


def check_locator(repository, approved, *, desired=None):
    checkout = repository.checkout
    directory = checkout / LOCATOR.parent
    if directory.resolve() != directory:
        hold("DIRECTED_INPUT_COLLISION", "the instruction locator traverses a symlink")
    if repository.run(["--no-literal-pathspecs", "check-ignore", "--no-index", "--quiet", "--", str(LOCATOR)], allowed=(0, 1)).returncode:
        hold("DIRECTED_INPUT_COLLISION", "the instruction locator is not ignored")
    if repository.run(["ls-files", "-z", "--", str(LOCATOR.parent)]).stdout:
        hold("DIRECTED_INPUT_COLLISION", "tracked content occupies the instruction locator")
    if directory.exists() and not directory.is_dir():
        hold("DIRECTED_INPUT_COLLISION", "the instruction locator is not a directory")
    for path in directory.iterdir() if directory.exists() else ():
        versions = [entries[path.name]["sha256"] for entries in (approved, desired or {}) if path.name in entries]
        if not versions or path.is_symlink() or not path.is_file() or digest(path.read_bytes()) not in versions:
            hold("DIRECTED_INPUT_CHANGED", "unknown or changed content in the instruction locator")
    if desired is None:
        for name, ref in approved.items():
            path = directory / name
            if not path.is_file() or digest(protected_bytes(path)) != ref["sha256"]:
                hold("DIRECTED_INPUT_CHANGED", "an agent-visible input is missing or changed")


def publish_inputs(repository, previous, desired):
    check_locator(repository, previous, desired=desired)
    directory = repository.checkout / LOCATOR.parent
    directory.mkdir(parents=True, exist_ok=True)
    for name, ref in desired.items():
        destination = directory / name
        data = read_evidence(ref)
        if destination.exists() and protected_bytes(destination) == data:
            continue
        # Atomic replacement of a verified disposable copy. Unknown files stay untouched.
        temporary = repository.checkout / LOCATOR.parent.parent / f".forksync-{uuid4().hex}"
        try:
            with temporary.open("xb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, destination)
        finally:
            if temporary.exists():
                temporary.unlink()
    check_locator(repository, desired)


def focused_command_outcomes(export, observation, shell_action):
    """A native tool status alone says nothing about the command's exit."""
    commands = []
    calls = {event.call_id: event for event in observation.tool_events if event.name == shell_action}
    messages = export.get("messages")
    for message in messages if isinstance(messages, list) else ():
        if not isinstance(message, dict):
            continue
        info = message.get("info", message)
        if not isinstance(info, dict) or info.get("id") not in observation.assistant_message_ids:
            continue
        parts = message.get("parts", message.get("content"))
        for part in parts if isinstance(parts, list) else ():
            if not isinstance(part, dict) or part.get("type") != "tool":
                continue
            call_id = part.get("callID", part.get("id"))
            event = calls.get(call_id) if isinstance(call_id, str) else None
            state = part.get("state")
            if event is None or not isinstance(state, dict) or event.status not in {"completed", "error"}:
                continue
            metadata = state.get("metadata")
            exit_code = metadata.get("exit") if isinstance(metadata, dict) else None
            command = (event.input or {}).get("command")
            if type(exit_code) is int and isinstance(command, str):
                commands.append(dict(call_id=call_id, assistant_message_id=info["id"],
                                     command=command, workdir=metadata.get("cwd"), exit_code=exit_code))
    return commands


def build_invocation(controller, role, turn_id, binding):
    batch = controller.batch
    authority, details = batch["authority"], batch["details"]
    config = authority["config"]
    candidate = details.get("final_candidate") if role == "accept" else None
    scope = config["validation"]["policy"]["qualification"]["approved_scope"]
    purpose = ("final_followup" if details["findings"] or details.get("review_followup") else "final") if role == "accept" else "implement"
    manifest = {"candidate": candidate, "checkpoint": details["current_checkpoint"],
                "validation": details.get("validation_ref"), "references": authority["references"],
                "authority_sha256": batch["authority_sha256"], "findings": details["findings"],
                "knowledge": details.get("candidate_knowledge"), "binding": binding,
                "review_followup": details.get("review_followup"),
                "probe_sha256": controller.verify_configured_probe()}
    manifest_hash = identity(manifest)
    directory = controller.repository.checkout / LOCATOR.parent
    visible = details.get("visible", {}).copy()

    def save(name, data):
        visible[name] = controller.store.receipt(batch["batch_id"], data)
        return str(directory / name)

    documents = {name: save(name, read_evidence(ref)) for name, ref in authority["documents"].items()}
    draft = details["draft"].copy()
    draft["evidence_ref"] = save("draft-evidence.json", read_evidence(draft["evidence_ref"]))
    receipt = details.get("last_validation")
    candidate_name = f"Final candidate: {candidate['commit']} (tree {candidate['tree']}, parent {candidate['parent']})" if candidate else (
        f"Current checkpoint: {details['current_checkpoint']['commit']} (tree {details['current_checkpoint']['tree']})")
    findings = [dict(finding["payload"], id=finding_id, source_turn_id=finding["source_turn_id"])
                for finding_id, finding in details["findings"].items() if finding["status"] != "closed"]
    recipe = authority["recipe"]
    previous = {}
    index = []
    for turn in details["turns"]:
        name = f"report-{turn['turn_id']}.md"
        visible[name] = turn["report"]
        report = str(directory / name)
        previous[turn["role"]] = report
        entry = {key: turn[key] for key in ("turn_id", "role", "purpose", "status", "request_hash")}
        entry.update(report=report, candidate=turn["candidate"])
        if turn.get("focused_commands"):
            name = f"focused-{turn['turn_id']}.json"
            visible[name] = turn["focused_commands"]
            entry["focused_commands"] = str(directory / name)
        index.append(entry)
    history = save("history.json", canonical(index).encode())
    references = {}
    applicable = applicable_references(authority)
    for reference_id, reference in authority["references"].items():
        entry = {key: reference[key] for key in ("candidate_commit", "candidate_tree")}
        entry["applicable"] = reference_id in applicable
        entry["exit_code"] = reference.get("exit_code")
        entry["failure_observation_ids"] = sorted(reference["failures"])
        entry["failures"] = [dict(id=failure_id, command_id=obs["command_id"],
                                  test_identity=obs["test_identity"], outcome=obs["outcome"])
                             for failure_id, obs in sorted(reference["failures"].items())]
        for field, suffix in (("archive", "zip"), ("inventory", "json")):
            artifact = reference.get(field)
            if artifact:
                name = f"reference-{artifact['sha256']}.{suffix}"
                visible[name] = artifact
                entry[field] = str(directory / name)
        references[reference_id] = entry
    state = dict(schema_version=1, batch_id=batch["batch_id"], role=role, repository=config["checkout"],
                 work_branch=details["work_branch"], review_scope=scope, review_purpose=purpose if candidate else None,
                 U0=config["accepted_upstream"], F0=config["accepted_fork"], E=config["endpoint"], T=config["ultimate_target"],
                 draft=draft, current_checkpoint=details["current_checkpoint"]["commit"],
                 current_tree=details["current_checkpoint"]["tree"], final_candidate=candidate,
                 authority=documents, validation_recipe={"path": recipe["argv"][-1], "argv_prefix": recipe["argv"],
                    "command": recipe["command"], "environment": config["validation"]["environment"], "sha256": recipe["sha256"]},
                 runtime={"executable_sha256": config["runtime"]["executable"]["sha256"],
                          **{name: controller.binding(name) for name in ("implement", "accept")}},
                 latest_validation=receipt, reference_evidence=references, open_findings=findings, history=history,
                 review_followup=details.get("review_followup"),
                 previous_implementation=previous.get("implement"),
                 previous_review=previous.get("accept"),
                 evidence_manifest_sha256=manifest_hash, candidate_knowledge=details.get("candidate_knowledge"),
                 budget={**details["consumption"], **config["limits"]},
                 execution_boundaries="Use the authorized checkout and exact frozen project inputs.",
                 validation_environment=f"Run the frozen argv from {config['checkout']}.",
                 boundaries={"protected_paths": controller.protected_paths, "git_mutations": "forbidden", "live_services": "forbidden"})
    if receipt:
        evidence = {}
        for source, key, suffix in (("archive", "raw_receipt_ref", "zip"),
                                    ("observations_ref", "observations_ref", "json")):
            artifact = receipt.get(source)
            if artifact:
                name = f"validation-{artifact['sha256']}.{suffix}"
                visible[name] = artifact
                evidence[key] = str(directory / name)
        evidence["coverage_ref"] = save("validation-coverage.json", canonical({
            "selection": receipt["selection"], "coverage_changes": receipt["coverage_changes"],
            "failures": receipt["failures"], "exclusions": receipt["exclusions"],
            "exit_code": receipt["exit_code"],
        }).encode())
        limitations = sorted({limitation for facts in receipt["selection"].values()
                                for limitation in facts.get("limitations", [])})
        state["latest_validation"] = {
            key: receipt[key] for key in ("receipt_id", "candidate_commit", "candidate_tree", "exit_code", "execution_complete")
        } | dict(coverage_changes=sorted(receipt["coverage_changes"]),
                 failure_observation_ids=sorted(receipt["failures"]),
                 limitations=limitations) | evidence
    save("batch-state.json", canonical(state).encode())
    body = read_evidence(authority["instructions"][role]).decode()
    schema = canonical(IMPLEMENT if role == "implement" else ACCEPT)
    coverage_guidance = ""
    if role == "accept":
        coverage_guidance = (
            "Use latest_validation.coverage_ref for coverage details. For removed upstream-only coverage "
            "whose retirement or nonapplicability is consistent with frozen authority, replace the replacement "
            "field with kind (retired or nonapplicable), authority_document (the batch-state authority key), "
            "and authority_excerpt (verbatim). Explain why it applies in assessment. "
            "Address material validation and coverage uncertainties in findings or missing_evidence: lanes "
            "marked incomplete in coverage_ref carry limitations (their native log does not list every passing "
            "test), and aggregate counts alone are not semantic proof, so examine material test, fixture and "
            "entrypoint changes for those lanes. Dispositions cite exact failure identities from coverage_ref; "
            "never invent test identities.\n"
        )
    text = (f"{body}\n## Controller invocation\nBatch: {batch['batch_id']}  Role: {role}  Purpose: {purpose}\n"
            f"{candidate_name}\nBatch state: {LOCATOR}\n"
            f"{coverage_guidance}"
            f"Respond normally, then end with exactly one fenced JSON object\n{schema}\nNo text after it.\n")
    prompt = controller.store.receipt(batch["batch_id"], text.encode(), "md")
    return dict(turn_id=turn_id, role=role, purpose=purpose, scope=scope, candidate=candidate,
                manifest=manifest, manifest_sha256=manifest_hash, prompt=prompt, visible=visible)
