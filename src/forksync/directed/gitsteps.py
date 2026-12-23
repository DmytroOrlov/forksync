"""Journaled Git operations for directed batches."""

from dataclasses import asdict
from pathlib import Path
import os

from ..git_engine import decode_path, OperationAuthority
from .series import reconstruct, verify_delivery
from .state import digest, hold, identity


def git_identity(repository):
    refs = repository.run(["for-each-ref", "--format=%(refname) %(objectname) %(symref)"]).stdout
    config = repository.run(["config", "--local", "--null", "--list"]).stdout
    # Both hashes describe the same observation. Keep all local refs, tags,
    # symbolic targets and ForkSync retention refs in the second digest.
    local = b"".join(line for line in refs.splitlines(keepends=True) if not line.startswith(b"refs/remotes/"))
    return dict(refs_sha256=digest(refs), non_remote_refs_sha256=digest(local), local_config_sha256=digest(config))


def git_matches(expected, actual, *, released=False):
    if not isinstance(expected, dict) or not isinstance(actual, dict):
        return False
    # Old journals have only the all-refs hash. It must still match exactly.
    original = {"refs_sha256", "local_config_sha256"}
    if set(expected) == original:
        return expected == {k: v for k, v in actual.items() if k != "non_remote_refs_sha256"}
    if set(actual) != set(expected) or set(expected) != original | {"non_remote_refs_sha256"}:
        return False
    return (expected == actual or
            (released and all(expected[k] and expected[k] == actual[k]
                              for k in ("non_remote_refs_sha256", "local_config_sha256"))))


def ref(branch):
    return f"refs/heads/{branch}"


def checked_tip(repository, branch):
    if repository.run(["symbolic-ref", "-q", ref(branch)], allowed=(0, 1, 128)).returncode == 0:
        hold("DIRECTED_SYMBOLIC_REF", "protected branch refers symbolically to another ref")
    return repository.ref_value(ref(branch))


def git_authority(controller, branch, head):
    batch = controller.batch
    config = batch["authority"]["config"]
    return OperationAuthority(
        project_id=batch["project_id"], run_id=batch["batch_id"], attempt_id=batch["batch_id"],
        checkout=controller.repository.checkout, accepted_upstream=config["accepted_upstream"],
        accepted_fork=config["accepted_fork"], selected_endpoint=config["endpoint"],
        ultimate_target=config["ultimate_target"], original_branch=config["destination_branch"],
        original_head=config["accepted_fork"], expected_branch=branch, expected_head=head,
    )


def exact_workspace(repository, branch, commit, tree=None):
    observation = repository.observe()
    if observation.branch != branch or observation.head != commit or not observation.clean or (
            tree is not None and observation.tree != tree):
        hold("DIRECTED_WORKSPACE_CHANGED", "checkout does not equal the expected clean branch and commit")
    return observation


def git_step(controller, kind):
    repository, store, batch, lock = controller.repository, controller.store, controller.batch, controller.lock
    details, config = batch["details"], batch["authority"]["config"]
    destination, fork = config["destination_branch"], config["accepted_fork"]
    work = details["work_branch"]
    pending = store.pending()

    if kind == "destination_init":
        expected = details["initial_destination"]
        intent = {"branch": destination, "old": expected, "new": fork}
        effect = pending or store.begin(batch, kind, intent)
        exact_workspace(repository, details["initial_branch"], fork)
        tip = checked_tip(repository, destination)
        if tip != fork:
            if tip != expected or tip is not None:
                hold("DIRECTED_DESTINATION_MOVED", "destination initialization found a third ref")
            controller.check_stop()
            if not repository.update_ref_cas(lock, ref(destination), fork, None).updated:
                hold("DIRECTED_DESTINATION_MOVED", "destination initialization CAS failed")
        if checked_tip(repository, destination) != fork:
            hold("DIRECTED_DESTINATION_MOVED", "initialization did not create the expected destination")
        controller.complete(effect, "draft", {"destination_tip": fork})
        return

    if kind == "draft":
        authority = git_authority(controller, details["initial_branch"], fork)
        effect = pending or store.begin(batch, kind, {"anchor": fork})
        repository.verify_admission(lock, authority, require_clean=True)
        # A lost merge-tree result has no workspace/ref effect. Once a commit is
        # recorded, every retry retains that same object and stage identities.
        draft = repository.prepare_draft(lock, authority)
        intent = effect["intent"]
        evidence = draft.as_evidence()
        if "draft_commit" not in intent:
            commit = repository.create_provisional_commit(lock, authority, draft.result_tree)
            intent = dict(intent, draft_commit=commit.commit, evidence=evidence)
            store.amend_intent(effect, intent)
        if evidence != intent["evidence"]:
            hold("DIRECTED_DRAFT_CHANGED", "the recovered draft differs from recorded merge evidence")
        commit = repository.commit_details(intent["draft_commit"])
        if commit.tree != draft.result_tree or commit.parents != (config["endpoint"],):
            hold("DIRECTED_DRAFT_CHANGED", "draft commit differs from recorded source")
        retained = repository.retain_draft_objects(lock, authority, draft, commit.commit)
        for index, oid in enumerate(config.get("reference_series", ())):
            retained += (repository.retain_candidate(lock, authority, f"source-{index}", oid),)
        provisional = repository.retain_provisional(lock, authority, commit.commit, sequence=0)
        draft_ref = store.receipt(batch["batch_id"], controller.json_bytes(evidence))
        details["draft"] = dict(commit=commit.commit, tree=commit.tree, clean=draft.clean,
                                conflicted_paths=[os.fsdecode(path) for path in draft.conflicted_paths],
                                evidence_ref=draft_ref)
        details["current_checkpoint"] = dict(commit=commit.commit, tree=commit.tree, parent=config["endpoint"])
        details["checkpoints"].append(dict(details["current_checkpoint"], checkpoint_id=f"{batch['batch_id']}:0",
                                            batch_id=batch["batch_id"], seq=0, kind="draft", source_turn_id=None,
                                            retained_ref=provisional.ref))
        controller.complete(effect, "activate", {"retained": [asdict(item) for item in (*retained, provisional)]})
        return

    if kind == "activate":
        commit = details["draft"]["commit"]
        effect = pending or store.begin(batch, kind, {"branch": work, "old": details["initial_branch"], "new": commit})
        observation = repository.observe()
        if (observation.branch, observation.head) != (work, commit):
            authority = git_authority(controller, details["initial_branch"], fork)
            repository.activate_integration_branch(lock, authority, work, commit)
        exact_workspace(repository, work, commit, details["draft"]["tree"])
        if checked_tip(repository, destination) != fork or checked_tip(repository, work) != commit:
            hold("DIRECTED_WORKSPACE_CHANGED", "activation refs do not match the recorded effect")
        controller.complete(effect, "shape" if config["skip_implement"] and details["draft"]["clean"] else "implement",
                            {"branch": work, "commit": commit})
        return

    if kind == "return_checkout":
        commit = details["final_candidate"]["commit"]
        effect = pending or store.begin(batch, kind, {"source": work, "destination": destination, "commit": commit})
        if checked_tip(repository, destination) != commit:
            hold("DIRECTED_DESTINATION_MOVED", "accepted destination changed before return checkout")
        runtime = details["runtime"]
        if runtime:
            from .native import limits, stop_client
            if not (Path(runtime.get("launch_directory", runtime["root"])) / "stop.json").exists():
                controller.require_quiet()
            stop_client(runtime, limits(controller.runtime), details["session_history"])
        if repository.observe().branch != destination:
            exact_workspace(repository, work, commit, details["final_candidate"]["tree"])
            repository.run(["switch", "--no-overwrite-ignore", destination])
        exact_workspace(repository, destination, commit, details["final_candidate"]["tree"])
        controller.complete(effect, "done", {"branch": destination, "commit": commit})
        return

    anchor = details["current_checkpoint"]
    authority = git_authority(controller, work, anchor["commit"])
    if kind == "shape":
        controller.require_quiet()
        expected = dict(old=anchor, branch=work, parent=config["endpoint"])
        if config.get("reference_series"):
            turn = details["turns"][-1] if details["turns"] else None
            expected["owners"] = turn["result"].get("owners", {}) if turn else {}
        effect = pending or store.begin(batch, kind, expected)
        intent = effect["intent"]
        if any(intent.get(key) != value for key, value in expected.items()):
            hold("DIRECTED_CHECKPOINT_CHANGED", "shape intent no longer matches the migrated checkpoint")
        if "new" in intent:
            new = intent["new"]
        elif "owners" in expected:
            repository.verify_admission(lock, authority, require_clean=True)
            exact_workspace(repository, work, anchor["commit"], anchor["tree"])
            try:
                new = reconstruct(repository, lock, config, anchor["tree"], intent["owners"], effect["created_at"],
                                  project=batch["authority"].get("series_projection", False))
            except ValueError as exc:
                # No ref has moved. The next ordinary IMPLEMENT owns the correction.
                issue = dict(tree=anchor["tree"], reason=str(exc))
                repeated = details.get("series_issue") == issue
                details["series_issue"] = issue
                controller.complete(effect, "implement", issue)
                if repeated:
                    hold("DIRECTED_NO_PROGRESS", "repeated unresolved series ownership: " + str(exc))
                return
        else:
            commit = repository.create_provisional_commit(lock, authority, anchor["tree"])
            new = dict(commit=commit.commit, tree=commit.tree, parent=config["endpoint"])
        if new["tree"] != anchor["tree"]:
            hold("DIRECTED_SERIES_TREE", "shape would change the migrated checkpoint tree")
        verify_delivery(repository, config, new)
        if "new" not in intent:
            intent = dict(intent, new=new)
            store.amend_intent(effect, intent)
        controller.check_stop()
        if controller.recipe_evolution:
            if "candidate_recipe" not in intent:
                # Pin the protected copy before retaining or adopting the candidate.
                intent = dict(intent, candidate_recipe=controller.shaped_recipe(new, prepare=True))
                store.amend_intent(effect, intent)
            controller.shaped_recipe(new, reference=intent["candidate_recipe"])
        knowledge = controller.candidate_knowledge(new["commit"])
        controller.check_stop()
        kept = repository.retain_candidate(lock, authority, effect["effect_id"], new["commit"])
        observed_tip = checked_tip(repository, work)
        if observed_tip != new["commit"]:
            if observed_tip != anchor["commit"]:
                hold("DIRECTED_WORK_REF_MOVED", "work branch has a third tip during shaping")
            repository.adopt_candidate_commit(lock, authority, new["commit"])
        exact_workspace(repository, work, new["commit"], new["tree"])
        if controller.recipe_evolution:
            details["candidate_recipe"] = intent["candidate_recipe"]
        if "owners" in intent:
            details.pop("series_issue", None)
            details["series_owners"] = intent["owners"]
        details["final_candidate"] = new
        details["current_checkpoint"] = new
        details["candidate_knowledge"] = knowledge
        details["last_validation"] = None
        details["validation_ref"] = None
        details["final_review"] = None
        details.pop("review_followup", None)
        details.pop("readiness_turn_id", None)
        details.pop("validation_retry", None)
        controller.complete(effect, "accept" if controller.review_before_validation else "validation",
                            {"candidate": new, "retained_ref": kept.ref})
        return

    if kind == "checkpoint":
        controller.require_quiet()
        delta = details["attributable_delta"]
        if not pending and not git_matches(delta.get("git_identity"), git_identity(repository), released=True):
            hold("DIRECTED_UNKNOWN_WORK", "Git state changed after terminal checkpoint admission")
        effect = pending or store.begin(batch, kind, {"workspace": delta["workspace"], "old": anchor,
                                                     "source_turn_id": delta["turn_id"], "branch": work})
        intent = effect["intent"]
        current = repository.observe()
        if "new" not in intent:
            if current.snapshot() == intent["workspace"]:
                prepared = repository.stage_workspace_changes(lock, authority, current)
            else:
                prepared = repository.reconcile_workspace_staging(lock, authority, intent["workspace"])
            new = dict(commit=prepared.commit, tree=prepared.tree, parent=prepared.parent)
            intent = dict(intent, new=new)
            store.amend_intent(effect, intent)
        new = intent["new"]
        controller.check_commit(new)
        seq = len(details["checkpoints"])
        retained = repository.retain_provisional(lock, authority, new["commit"], sequence=seq)
        tip = checked_tip(repository, work)
        if tip != new["commit"]:
            if tip != anchor["commit"]:
                hold("DIRECTED_WORK_REF_MOVED", "work branch has a third tip during checkpoint")
            verified = repository.verify_admission(lock, authority, require_clean=False)
            if (verified.snapshot()["content_identity"] != intent["workspace"]["content_identity"]
                    or not verified.worktree_matches_index or repository.index_tree() != new["tree"]):
                hold("DIRECTED_CHECKPOINT_CHANGED", "staging no longer matches the retained checkpoint")
            if not repository.update_ref_cas(lock, ref(work), new["commit"], anchor["commit"]).updated:
                hold("DIRECTED_WORK_REF_MOVED", "checkpoint CAS failed")
        exact_workspace(repository, work, new["commit"], new["tree"])
        details["checkpoints"].append(dict(new, checkpoint_id=f"{batch['batch_id']}:{seq}", batch_id=batch["batch_id"],
                                            seq=seq, kind="implement", source_turn_id=delta["turn_id"],
                                            retained_ref=retained.ref))
        details["current_checkpoint"] = new
        details["attributable_delta"] = None
        controller.complete(effect, delta["next_operation"], {"checkpoint": new, "retained_ref": retained.ref})
        return

    if kind == "restore":
        controller.require_quiet()
        effect = pending or store.begin(batch, kind, details["restore_delta"])
        intent = effect["intent"]
        observed = repository.observe()
        if intent["anchor"] != anchor:
            hold("DIRECTED_RESTORE_STALE", "restore anchor changed after attribution")
        if not observed.clean:
            if identity(observed.snapshot()) != intent["workspace_sha256"]:
                hold("DIRECTED_UNKNOWN_WORK", "restore would touch work outside the exact attributed snapshot")
            repository.rollback_to_anchor(lock, authority, anchor["commit"],
                                          tuple(decode_path(item) for item in intent["allowed_paths"]))
        exact_workspace(repository, work, anchor["commit"], anchor["tree"])
        details["restore_delta"] = None
        controller.complete(effect, "accept", {"restored": anchor})
        return

    raise ValueError(f"unknown Git operation {kind}")


def retirement_position(controller, intent, *, allow_destination):
    """Only recovery may find the checkout already returned to F0."""
    repository = controller.repository
    work, destination = intent["work_branch"], intent["destination"]
    checkpoint, fork = intent["checkpoint"], intent["fork"]
    if checked_tip(repository, destination) != fork:
        hold("DIRECTED_DESTINATION_MOVED", "retirement requires the unchanged destination at F0")
    if (checked_tip(repository, work) != checkpoint["commit"]
            or repository.tree_of(checkpoint["commit"]) != checkpoint["tree"]):
        hold("DIRECTED_WORK_REF_MOVED", "the work branch no longer retains the recorded checkpoint")
    for retained in controller.details["checkpoints"]:
        if repository.ref_value(retained["retained_ref"]) != retained["commit"]:
            hold("DIRECTED_CHECKPOINT_CHANGED", "a retained checkpoint ref moved")
    returned = allow_destination and repository.observe().branch == destination
    branch, head = (destination, fork) if returned else (work, checkpoint["commit"])
    repository.verify_admission(controller.lock, git_authority(controller, branch, head), require_clean=True)
    exact_workspace(repository, branch, head, None if returned else checkpoint["tree"])
    return returned
