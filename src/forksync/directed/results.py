"""Controller invocation, agent-visible inputs and current-turn result envelopes."""

import os
from pathlib import Path
import re
import shlex
from uuid import uuid4

from .config import LOCATOR, shape, string, strings
from .git_evidence import git_evidence
from .state import canonical, digest, hold, identity, protected_bytes, read_evidence, unique_json
from .validation import applicable_references

# The empty object in the result example cannot show which proposal keys are valid.
PROPOSAL_RULE = (
    'Use "knowledge_proposals": {} when there are no proposals. Otherwise use a JSON object '
    'with one or both keys "keepers" and "seams" only. Each value must be one non-empty string. '
    'Combine multiple notes for a key in that string. Do not use arrays or nested objects.'
)

IMPLEMENT = {
    "schema_version": "forksync-implement-result/1", "status": "ready_for_acceptance|continue|hold",
    "summary": "non-empty", "remaining_obligations": [], "findings_addressed": [],
    "blockers": [], "knowledge_proposals": {},
}
LEGACY_ACCEPT_VERSION = "forksync-accept-result/2"
ACCEPT = {
    "schema_version": "forksync-accept-result/3", "verdict": "pass|findings|hold",
    "purpose": "echo dispatched purpose", "candidate_commit": "echo exact candidate",
    "candidate_tree": "echo exact tree", "findings": [{
        "id": "F1", "requirement": "...", "owner": "...", "evidence": "...", "required_outcome": "...",
        "decisive_verification": "...", "blocking": True,
    }], "missing_evidence": [], "resolved_finding_ids": [],
    "validation_assessment": "evidence-linked explanation or null",
    "knowledge_proposals": {},
}


def finding_ids(value, invocation, open_ids):
    """Expand only references from this dispatch. Keep journal identities canonical."""
    supplied = strings(value)
    manifest = invocation.get("manifest", {})
    if "finding_refs" not in manifest:
        return supplied
    refs = manifest["finding_refs"]
    if (identity(manifest) != invocation["manifest_sha256"] or not isinstance(refs, dict)
            or len(refs) != len(open_ids) or set(refs.values()) != open_ids
            or any(not re.fullmatch(r"T[1-9][0-9]*\.[1-9][0-9]*", key) for key in refs)):
        raise ValueError("finding references do not match the dispatched obligations")
    # Reject an alias plus its canonical ID just as we reject a repeated ID.
    return strings([refs.get(name, name) for name in supplied])


def parse_result(text, invocation, open_ids, *, blocking_ids=None):
    try:
        fences = re.finditer(r"(?ms)^\x60\x60\x60(json)?[ \t]*\n(.*?)^\x60\x60\x60[ \t]*(?=\n|$)", text)
        matches = [match for match in fences if match[1] or match[2].lstrip().startswith("{")]
        if len(matches) != 1 or text[matches[0].end():].strip():
            raise ValueError("one terminal fenced JSON result is required")
        value = unique_json(matches[0][2])
        role = invocation["role"]
        schema = IMPLEMENT if role == "implement" else ACCEPT
        # An invocation recorded before v3 has the original v2 contract. Its
        # retained prompt and result must still be checked, never relabelled.
        expected = invocation.get("result_schema_version", IMPLEMENT["schema_version"] if role == "implement"
                                  else LEGACY_ACCEPT_VERSION)
        if role == "accept" and expected == LEGACY_ACCEPT_VERSION:
            schema = dict(ACCEPT, schema_version=LEGACY_ACCEPT_VERSION, scope="echo entire dispatched scope")
        shape(value, " ".join(schema))
        if value["schema_version"] != schema["schema_version"] or expected != schema["schema_version"]:
            raise ValueError("result schema version differs")
        try:
            proposals = shape(value["knowledge_proposals"], "", "keepers seams")
            for proposal in proposals.values():
                string(proposal)
        except ValueError as exc:
            raise ValueError(PROPOSAL_RULE) from exc
        if role == "implement":
            string(value["summary"])
            strings(value["remaining_obligations"])
            strings(value["blockers"])
            value["findings_addressed"] = finding_ids(value["findings_addressed"], invocation, open_ids)
            addressed = set(value["findings_addressed"])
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
            if (value["candidate_commit"] != candidate["commit"] or value["candidate_tree"] != candidate["tree"]
                    or (expected == LEGACY_ACCEPT_VERSION and value["scope"] != invocation["scope"])):
                hold("DIRECTED_REVIEW_STALE", "review source or scope differs from the controller dispatch")
            strings(value["missing_evidence"])
            value["resolved_finding_ids"] = finding_ids(value["resolved_finding_ids"], invocation, open_ids)
            if not set(value["resolved_finding_ids"]) <= open_ids:
                raise ValueError("review cites unknown findings")
            if not isinstance(value["findings"], list):
                raise ValueError("review findings must be a list")
            if value["validation_assessment"] is not None and not isinstance(value["validation_assessment"], str):
                raise ValueError("validation_assessment must be a string or null")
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


def _native_text(content, *, shell, metadata):
    """OpenCode puts read and shell results in ToolStateCompleted.content."""
    if not isinstance(content, list) or not content:
        return None
    # Shell sends the capture first and a separate exit/timeout notice last.
    # A read may include attachments. Never copy file URIs into the receipt.
    blocks = content[:1] if shell else content
    text = "\n".join(block["text"] for block in blocks
                     if isinstance(block, dict) and block.get("type") == "text"
                     and isinstance(block.get("text"), str))
    if not text.strip():
        return None
    if shell and (metadata.get("status") == "running" or metadata.get("timeout") or metadata.get("killed")
                  or text.strip() in {"(no output)", "(no output, exit code 0)",
                                      "Shell command output is no longer available."}
                  or text.startswith("Exit code: ")):
        return None
    return text


def focused_command_outcomes(export, observation, shell_action):
    """A native tool status alone says nothing about the command's exit."""
    commands = []
    calls = {event.call_id: event for event in observation.tool_events
             if event.name in {shell_action, "read"} and event.status in {"completed", "error"}}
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
            if (event is None or not isinstance(state, dict)
                    or part.get("tool", part.get("name", event.name)) != event.name
                    or state.get("status", event.status) != event.status
                    or state.get("input", event.input) != event.input):
                continue
            inputs = event.input or {}
            metadata = state.get("metadata")
            metadata = metadata if isinstance(metadata, dict) else {}
            output = state.get("output") or metadata.get("output") or state.get("error")
            if not output and event.status == "completed":
                output = _native_text(state.get("content"), shell=event.name == shell_action, metadata=metadata)
            item = dict(call_id=call_id, assistant_message_id=info["id"], tool=event.name)
            if event.name != shell_action:
                # Retain attribution without publishing arbitrary file contents.
                path = inputs.get("filePath", inputs.get("path"))
                if not path or not output or event.status != "completed":
                    continue
                item.update(path=path, output_sha256=identity(output))
            else:
                command = inputs.get("command")
                code = metadata.get("exit")
                if not isinstance(command, str) or (type(code) is not int and not output):
                    continue
                item.update(command=command, workdir=metadata.get("cwd") or inputs.get("workdir"),
                            exit_scope="shell", exit_code=code if type(code) is int else None,
                            child_exit_code=None, output=output)
            commands.append(item)
            del calls[call_id]
    return commands


def new_observations(turn, previous, *, successful_shell=False):
    """Compare observed facts on this checkpoint, ignoring fresh dispatch identifiers."""
    def facts(record):
        if not record.get("focused_commands"):
            return set()
        evidence = unique_json(read_evidence(record["focused_commands"]))
        return {identity({k: v for k, v in item.items() if k not in {"call_id", "assistant_message_id"}})
                for item in evidence["commands"] if (item.get("output") or item.get("output_sha256"))
                and (not successful_shell or (item.get("exit_scope") == "shell" and item.get("exit_code") == 0))}

    current = facts(turn)
    for prior in reversed(previous):
        if not current:
            break
        if prior["manifest"]["checkpoint"] != turn["manifest"]["checkpoint"]:
            break
        if (prior["role"] == "implement" and prior["result"]
                and prior["result"]["summary"] == turn["result"]["summary"]):
            return False
        current -= facts(prior)
    return bool(current)


def build_invocation(controller, role, turn_id, binding):
    batch = controller.batch
    authority, details = batch["authority"], batch["details"]
    config = authority["config"]
    candidate = details.get("final_candidate") if role == "accept" else None
    scope = config["validation"]["policy"]["qualification"]["approved_scope"]
    purpose = "implement"
    if role == "accept":
        if controller.needs_readiness():
            purpose = "readiness"
        else:
            purpose = "final_followup" if details["findings"] or details.get("review_followup") else "final"
    manifest = {"candidate": candidate, "checkpoint": details["current_checkpoint"],
                "validation": details.get("validation_ref"), "references": authority["references"],
                "authority_sha256": batch["authority_sha256"],
                "findings": {key: item.copy() for key, item in details["findings"].items()},
                "knowledge": details.get("candidate_knowledge"), "binding": binding,
                "review_followup": details.get("review_followup")}
    if candidate and controller.review_before_validation:
        manifest["readiness_turn_id"] = details.get("readiness_turn_id")
        manifest["validation_retry"] = details.get("validation_retry")
    if candidate and controller.recipe_evolution:
        manifest["candidate_recipe"] = details["candidate_recipe"]
    if notes := details.get("engineering_context"):
        manifest["engineering_context"] = notes.copy()
    approval = controller.active_inherited_red_review()
    if approval:
        manifest["inherited_red_review"] = approval
    # The ordinal advances only on a recorded turn. Pending-prompt recovery
    # uses the already frozen mapping, including after a lost acknowledgement.
    open_ids = sorted(key for key, item in manifest["findings"].items() if item["status"] != "closed")
    refs = {f"T{len(details['turns']) + 1}.{i}": key for i, key in enumerate(open_ids, 1)}
    if refs:
        manifest["finding_refs"] = refs
    pins = dict(U0=config["accepted_upstream"], F0=config["accepted_fork"], E=config["endpoint"],
                C=(candidate or manifest["checkpoint"])["commit"])
    seams = read_evidence(authority["documents"]["fork-seams.md"]).decode()
    navigation = git_evidence(controller.repository, pins, seams)
    manifest["git_evidence_sha256"] = digest(navigation)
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
    findings = []
    for ref, key in refs.items():
        item = manifest["findings"][key]
        findings.append(dict(item["payload"], id=key, ref=ref, source_turn_id=item["source_turn_id"]))
    recipe = controller.shaped_recipe(candidate) if candidate else authority["recipe"]
    previous = {}
    index = []
    for turn in details["turns"]:
        name = f"report-{turn['turn_id']}.md"
        visible[name] = turn["report"]
        report = str(directory / name)
        previous[turn["role"]] = report
        entry = {key: turn[key] for key in ("turn_id", "role", "purpose", "status", "request_hash")}
        entry.update(report=report, candidate=turn["candidate"])
        if "reconciliation" in turn:
            entry["reconciliation"] = turn["reconciliation"]
        if turn.get("focused_commands"):
            name = f"focused-{turn['turn_id']}.json"
            visible[name] = turn["focused_commands"]
            entry["focused_commands"] = str(directory / name)
        index.append(entry)
    history = save("history.json", canonical(index).encode())
    references = {}
    applicable = applicable_references(authority)
    for reference_id, reference in authority["references"].items():
        entry = {"id": reference_id, "candidate_commit": reference["candidate_commit"],
                 "candidate_tree": reference["candidate_tree"],
                 "applicable": reference_id in applicable,
                 "exit_code": reference.get("exit_code")}
        if controller.recipe_evolution:
            entry["recipe_sha256"] = reference["recipe_sha256"]
        artifact = reference.get("archive")
        if artifact:
            name = f"reference-{artifact['sha256']}.zip"
            visible[name] = artifact
            entry["archive"] = str(directory / name)
        references[reference_id] = entry
    state = dict(schema_version=1, batch_id=batch["batch_id"], role=role, repository=config["checkout"],
                 work_branch=details["work_branch"], review_scope=scope, review_purpose=purpose if candidate else None,
                 U0=config["accepted_upstream"], F0=config["accepted_fork"], E=config["endpoint"], T=config["ultimate_target"],
                 git_evidence=save("git-evidence.txt", navigation),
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
    state["allow_inherited_preexisting"] = bool(config["validation"]["policy"]["allow_inherited_preexisting"] or approval)
    if approval:
        state["inherited_red_review"] = dict(approval, comparison=save(
            f"inherited-red-{approval['comparison']['sha256']}.zip", read_evidence(approval["comparison"])))
    if controller.review_before_validation:
        state["validation_retry"] = None
        if retry := details.get("validation_retry"):
            name = f"focused-{retry['turn_id']}.json"
            if visible.get(name) != retry["focused_commands"]:
                hold("DIRECTED_EVIDENCE_STALE", "retry evidence does not match the retained turn")
            state["validation_retry"] = dict(retry, focused_commands=str(directory / name))
        state["readiness_review"] = next((entry for entry in index
                                         if entry["turn_id"] == details.get("readiness_turn_id")), None)
        prior = next((turn["result"] for turn in reversed(details["turns"])
                      if turn["role"] == "implement" and turn["status"] == "succeeded"), None)
        state["remaining_obligations"] = prior["remaining_obligations"] if prior else []
    if "f0_qualification" in authority:
        state["f0_qualification"] = authority["f0_qualification"]
        state["boundaries"]["git_mutations"] = (
            "forbidden in the maintained checkout; an independent disposable F0 comparison is allowed only when materially necessary")
    if receipt:
        evidence = {}
        for source, key, suffix in (("archive", "raw_receipt_ref", "zip"),
                                    ("stdout", "stdout_ref", "log"),
                                    ("stderr", "stderr_ref", "log")):
            artifact = receipt.get(source)
            if artifact:
                name = f"validation-{artifact['sha256']}.{suffix}"
                visible[name] = artifact
                evidence[key] = str(directory / name)
        state["latest_validation"] = {
            key: receipt[key] for key in ("receipt_id", "candidate_commit", "candidate_tree",
                                          "exit_code", "execution_complete", "writers_reconciled")
        } | evidence
    if controller.recipe_evolution:
        original = authority["recipe"]
        state["original_recipe"] = dict(original, path=save("original-recipe.py", read_evidence(
            {"path": original["argv"][-1], "sha256": original["sha256"]})))
        if candidate:
            state["validation_recipe"].update(recipe, metadata_sha256=manifest["candidate_recipe"]["sha256"])
            save("candidate-recipe.py", read_evidence({"path": recipe["argv"][-1], "sha256": recipe["sha256"]}))
            state["validation_recipe"]["source_copy"] = str(directory / "candidate-recipe.py")
        else:
            # Working bytes may change after dispatch, including restoration of a missing recipe.
            path = str(controller.repository.checkout / original["recipe"])
            argv = [*original["argv"][:-1], path]
            state["validation_recipe"] = dict(path=path, argv_prefix=argv, command=shlex.join(argv),
                                             environment=config["validation"]["environment"])
            state["validation_environment"] = f"Run the current working recipe from {config['checkout']}."
        if receipt:
            for key in ("recipe_sha256", "recipe_metadata_sha256", "argv"):
                state["latest_validation"][key] = receipt[key]
    if notes:
        state["engineering_context"] = [save(f"context-{key}.md", read_evidence(note["receipt"]))
                                        for key, note in notes.items()]
    save("batch-state.json", canonical(state).encode())
    body = read_evidence(authority["instructions"][role]).decode()
    result_schema = IMPLEMENT if role == "implement" else ACCEPT
    schema = canonical(result_schema)
    qualifier = "authorized" if controller.recipe_evolution else "frozen"
    coverage_guidance = (
        "batch-state.json links optional git_evidence. Look beyond the candidate diff when behavior moves "
        "or gains consumers. Check claimed exceptions against frozen authority and independent sources. "
        "New wording alone cannot date or authorize a constraint.\n"
        "Treat upstream E as the baseline. Migrate only the fork delta. Reuse applicable documentation and "
        "receipts. Preserve each comparable upstream test's outcome and coverage. Check changes in either "
        "direction for a fork contribution. Never debug, fix or request fixes for upstream defects or flakes. "
        "If such a failure still blocks acceptance under frozen policy, HOLD with the evidence.\n"
        f"Use the {qualifier} validation_recipe argv_prefix and environment for dependency preparation, "
        "installation and focused checks. Do not invoke a raw installer that can mutate Git configuration "
        "through lifecycle scripts. Preserve actual command exits. Never change repository refs or config.\n"
    )
    coverage_guidance += (
        "Full native profile runs (recipe with no arguments) belong to the controller, not to either agent. "
        "Do not start a duplicate full profile or launch shell jobs in the background. Use only proportionate "
        "foreground focused commands; wait for their real exit and cleanup before your terminal result. "
        "If evidence is missing, report actionable findings/readiness or HOLD using the required result schema; "
        "never end with an interim status promising a future verdict.\n"
    )
    if "f0_qualification" in authority:
        coverage_guidance += (
            "F0 is unmeasured, not green. The operator's exact approved scope defers only the timing "
            "of the full F0 measurement in the frozen validation guide. Do useful engineering first. "
            "If a material uncertainty really requires an executed F0 comparison, use read-only Git "
            "source access or a disposable independent checkout pinned to the exact F0, with hooks disabled "
            "and the frozen original recipe and approved public environment. This narrowly permits Git "
            "setup only in that scratch checkout, never changes to refs, hooks or config of the maintained "
            "repository. Run only the comparison needed, wait for cleanup and report exact source, "
            "observations and exit as engineering evidence. Do not turn an unknown or red F0 into a waiver. "
            + ("The exact receipt-bound operator amendment below governs final exit disposition.\n"
               if approval else "Final complete native validation of the exact candidate must exit zero and receive independent ACCEPT.\n")
        )
    if notes:
        coverage_guidance += (
            "Read engineering_context in batch-state.json. Address this operator evidence before readiness "
            "and assess it at final review. It cannot change frozen authority or waive obligations.\n"
        )
    if approval:
        coverage_guidance += (
            "EXACT-RECEIPT OPERATOR AMENDMENT: inherited_red_review in batch-state.json supersedes only "
            "the original zero-exit-only requirement for the bound candidate and complete red receipt. "
            "It is permission for independent final review, not acceptance or a failure waiver. "
            "Read the actual comparison ZIP and complete native receipt, plus relevant retained focused evidence. "
            "Verify reference source identity (E or F0), comparable test execution, coverage, outcomes and "
            "the fork's causal contribution for EVERY observed failure. Passing repeats or identical test files "
            "alone do not establish inheritance. If an individual material comparison is missing, use only the necessary "
            "focused native reference check in a disposable checkout pinned to E or F0 with Git hooks disabled; "
            "use the authorized recipe and environment and retain exact source, command, outcome and cleanup. "
            "Never mutate the maintained refs or start a complete reference profile. Preserve all positive and negative assertions, coverage, "
            "other frozen obligations and independent finding closure. Do not fix upstream or retry the full "
            "profile to chase green. PASS only with a concrete validation_assessment establishing that all red "
            "outcomes are inherited and no material gap remains; otherwise FINDINGS or HOLD. "
            "Use the actual nonzero receipt, never describe it as green.\n"
        )
    if controller.recipe_evolution:
        coverage_guidance += (
            "The original_recipe is protected F0 evidence. Preserve frozen behavior, assertions, exclusion scope, "
            "environment and permissions. Historical recipe hashes do not establish equivalence or excuse red. "
            "Never substitute F0 for missing or invalid candidate source. "
        )
        coverage_guidance += (
            "Adapt validation_recipe at its working path for native project changes. Restore a valid regular "
            "file there before use. Its working bytes may change during this turn.\n"
            if role == "implement" else
            "Inspect the exact prepared validation_recipe. Use its argv only with focused native arguments. Compare its source_copy to "
            "original_recipe.path and assess changed procedures, dependencies, assertions, exclusions and "
            "execution conditions against frozen obligations and each reference's applicability.\n"
        )
    if (role == "implement" and receipt and receipt["execution_complete"] and receipt["exit_code"] != 0
            and controller.repair_red_validation()):
        coverage_guidance += (
            "The last complete final native profile is red. Read the retained validation evidence first. "
            "Identify the failed check. Fix only a proven fork defect without weakening assertions or exclusions. "
            "Do not retry just to get a pass on a known upstream flake. Never invent a code edit. "
            "For a demonstrated intermittent failure, justify any retry with a changed premise and a successful "
            "run of the affected native lane. Preserve actual outcomes and explain the failed "
            "observation and new evidence in the normal ready_for_acceptance summary. Only a green complete "
            "controller receipt permits independent final ACCEPT. Never run the entire profile yourself. "
        )
        if controller.approved_validation_retry():
            coverage_guidance += (
                "The operator authorized one additional full qualification on this exact red candidate "
                "based on new engineering context. Assess the changed premise and record a new successful "
                "focused native check. The independent readiness gate, full green receipt and final ACCEPT "
                "remain mandatory. The permission applies only to this red receipt.\n"
            )
        elif details["current_checkpoint"]["tree"] in details.get("same_tree_validation_retries", {}):
            coverage_guidance += (
                "The unchanged-tree retry has already been used. Fix a proven fork regression or HOLD.\n"
            )
        else:
            coverage_guidance += (
                "One controller revalidation of this same tree is available after new successful focused evidence.\n"
            )
    if role == "implement" and receipt and not receipt["execution_complete"]:
        coverage_guidance += (
            "The last full native profile stopped before mandatory execution completed. Writer cleanup was "
            "reconciled separately. Read latest_validation stderr_ref and raw_receipt_ref, including the "
            "reported error and actual command exits. Correct only fork integration or recipe drift, verify "
            "the affected lanes and selection with focused commands, and preserve all required assertions. "
            "Do not expand exclusions or repeat the full profile. Readiness requires a repaired candidate.\n"
        )
    if role == "implement":
        coverage_guidance += (
            "findings_addressed contains ONLY exact IDs from open_findings; use [] when there are none. "
            "Do not put descriptions of fixes there. When ready_for_acceptance, remaining_obligations and "
            "blockers must be []. Controller validation and independent ACCEPT are not outstanding IMPLEMENT "
            "work. Separate release work outside the approved scope is not an IMPLEMENT obligation. "
            "If the previous implementation was incomplete "
            "only because of its terminal result envelope, inspect the retained checkpoint and report, "
            "reuse sufficient checks and valid work, and correct the envelope without repeating the task.\n"
        )
    if controller.review_before_validation and role == "implement":
        coverage_guidance += (
            "For a partial slice use continue and name concrete remaining_obligations. The controller "
            "preserves your checkpoint and continues IMPLEMENT without a whole-update review or full run. "
            "Read remaining_obligations and previous_implementation on continuation. Use ready_for_acceptance "
            "only when the entire selected update is ready for independent source and evidence review. "
            "Finish known repairs and decisive focused checks first. A readiness PASS is required before "
            "the controller may spend a full run.\n"
        )
    if purpose == "readiness":
        coverage_guidance += (
            "Review the complete shaped update before full validation. PASS here authorizes only the next "
            "controller run. The pending full profile is expected, never report its absence as a gap. "
            "Resolve every verified blocking ID in resolved_finding_ids. For an evidence-only gap use the "
            "local finding ID in missing_evidence. Reuse earlier work on followup. Never accept or promote "
            "on a readiness verdict. Do not copy review_scope into the JSON result.\n"
        )
        if details.get("validation_retry"):
            coverage_guidance += (
                "Review validation_retry against latest_validation and the exact focused commands in history. "
                "Require a successful check of the affected behavior and a material reason to repeat. Explain "
                "both in validation_assessment for PASS. Reject unrelated output or masked failures. "
                "Use the retry witness's admission_checkpoint and actual test output, not a pass quoted "
                "from an older candidate or a pipeline's successful shell exit.\n"
            )
    if role == "accept" and purpose != "readiness":
        if controller.review_before_validation:
            coverage_guidance += (
                "Read readiness_review and latest_validation. Reuse the independent semantic review, "
                "checking its continued applicability. Focus on the actual receipt, the frozen validation "
                "guide, changed evidence and explicit closure of verified findings. Reopen source review "
                "only where new information warrants it. Give the final verdict on the whole candidate.\n"
            )
        coverage_guidance += (
            "Assess the actual native validation evidence and applicable reference receipts. "
            "Account for every observed failure and material missing or changed coverage. "
            "Do not infer equivalence from matching names, counts or historically red lanes. "
            "For a nonzero final PASS, validation_assessment must explain the observed "
            "failures against applicable executed reference evidence, why frozen policy "
            "permits them, and why required behavior remains established. "
            "Report unresolved mandatory evidence instead of PASS. The controller binds the entire review_scope "
            "from batch-state to this invocation and its manifest; do not copy or shorten it into the JSON result. "
            "Do not treat isolated green repeats or unchanged file identities alone as permission for new red. "
            "If history contains an incomplete prior ACCEPT on the same candidate and validation receipt, "
            "read previous_review and reuse its sufficient semantic work. Correct the result envelope without "
            "repeating the investigation or the full validation. Preserve actionable findings and unresolved "
            "required evidence; reread the complete frozen scope, including any decisive-witness requirement. "
            "Limit findings to fork defects and required evidence gaps that fork engineering can resolve. "
            "A previously claimed closure is not sufficient if its required witness is missing.\n"
        )
    if refs:
        field = "findings_addressed" if role == "implement" else "resolved_finding_ids"
        # Longer inventories already live in the locator. Keep the footer bounded.
        choices = f"Current short IDs: {canonical(list(refs))}. " if len(refs) <= 32 else ""
        coverage_guidance += (
            f"For {field}, copy open_findings[].ref from this batch-state only. "
            f"{choices}Select each applicable ID once. "
            "Full open_findings[].id is also valid. Never reuse a previous turn's short IDs. "
            "New findings and missing_evidence keep review-local IDs.\n"
        )
    text = (f"{body}\n## Controller invocation\nBatch: {batch['batch_id']}  Role: {role}  Purpose: {purpose}\n"
            f"{candidate_name}\nBatch state: {LOCATOR}\n"
            f"{coverage_guidance}"
            f"{PROPOSAL_RULE}\n"
            f"Respond normally, then end with exactly one fenced JSON object\n{schema}\nNo text after it.\n")
    prompt = controller.store.receipt(batch["batch_id"], text.encode(), "md")
    return dict(turn_id=turn_id, role=role, purpose=purpose, scope=scope, candidate=candidate,
                manifest=manifest, manifest_sha256=manifest_hash, prompt=prompt, visible=visible,
                result_schema_version=result_schema["schema_version"])
