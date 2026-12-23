"""Strict directed configuration and immutable controller inputs."""

from dataclasses import asdict, dataclass, fields
from importlib.resources import files
import math
from pathlib import Path, PurePosixPath
import re
import stat

from ..outcomes import ForksyncError
from ..project_inputs import Limits
from ..validation_recipe import prepare_validation, verify_validation
from ..runtime.native import verify_executable
from .series import select_series, validate_series, verify_delivery
from .state import canonical, digest, hold, identity, protected_bytes, read_evidence, unique_json, write_once

LEGACY_INSTRUCTIONS = {
    "implement": ("implement-v3.md", "382b5714b40a3727ccd00c1979c9e07c2da607613f4667a741f5bef943a240de"),
    "accept": ("accept-alternative.md", "e4fb4fbb15a1279e186d8377d3e354efe50c8a0646cf8aa4d64a797779de4e73"),
}
PREVIOUS_ACCEPT = ("accept-v2.md", "1a4d24d011b061a46f32d4cf5c2d4533a7f410adf42525fab6c38d0b9cdaf857")
ACCEPT_V4 = ("accept-v4.md", "aec4bd0520b09a31e934991ebd53a669004b5182037b3c12afd463c927294779")
PREVIOUS_INSTRUCTIONS = {
    "implement": ("implement-v4.md", "af3421103382e66838bfe436083c18cc0d41f3ebf5ef5204d42ac0a9ad1fe554"),
    "accept": ("accept-v3.md", "fbe182819dbd48864d6ab4690f7d79a0c6cee757dd7dacd1724f4aef8e3431fa"),
}
V5_INSTRUCTIONS = {
    "implement": ("implement-v5.md", "87119efcb8dce954dce7f902b6c15cba18d3fe1678ed7772fd3d4924a97978dd"),
    "accept": ("accept-v5.md", "f3ac24039162d1c18246262a3787857dc883db42cc1721dc3c1064d180632f60"),
}
V6_INSTRUCTIONS = {
    "implement": ("implement-v6.md", "9a80fe3fe2ff892fb6962839c4945ff3cabdb5c4bfca499664eb85fa70640df3"),
    "accept": ("accept-v6.md", "651b0dbc827d9f6ce9213872b57c19ec316bd51270e24eb9ac1dc728be746de3"),
}
V7_INSTRUCTIONS = {
    "implement": ("implement-v7.md", "fd7d07324af5dc922ac5295bfab0e8327075206fae5bb1741e93927b8433034f"),
    "accept": ("accept-v7.md", "65eaf848f68913899b2e4d57ec626e1a862b82430b3e8f29d4c982d787191610"),
}
V8_INSTRUCTIONS = {
    "implement": ("implement-v8.md", "5d1d64f07c8e726ec9a24301d3b17dada7b2bb33a4f1fe90c1e17da38fa2da18"),
    "accept": ("accept-v8.md", "cda5fa9a40ae258550082beac0222f728663d034ecc71123bfbc9e51fc28603e"),
}
INSTRUCTIONS = V8_INSTRUCTIONS
LOCATOR = PurePosixPath("node_modules/.forksync-inputs/batch-state.json")
AUTHORITY_FILES = {"contract": "fork-contract.md", "keepers": "fork-keepers.md", "seams": "fork-seams.md"}
OID = r"[0-9a-f]{40}|[0-9a-f]{64}"
SHA256 = r"[0-9a-f]{64}"


def instruction_versions(role):
    versions = [pair[role] for pair in (V8_INSTRUCTIONS, V7_INSTRUCTIONS, V6_INSTRUCTIONS, V5_INSTRUCTIONS,
                                        PREVIOUS_INSTRUCTIONS, LEGACY_INSTRUCTIONS)]
    if role == "accept":
        versions.extend((ACCEPT_V4, PREVIOUS_ACCEPT))
    return {sha: name for name, sha in versions}


def shape(value, required, optional=""):
    keys = set(required.split())
    if not isinstance(value, dict):
        raise ValueError(f"expected a JSON object, got {type(value).__name__}")
    issues = []
    for label, names in (("missing", keys - value.keys()),
                         ("unexpected", value.keys() - keys - set(optional.split()))):
        if names:
            issues.append(f"{label} fields " + canonical(sorted(names)[:8])[:240])
    if issues:
        raise ValueError(", ".join(issues))
    return value


def string(value, pattern=None):
    if not isinstance(value, str) or not value.strip() or "\0" in value:
        raise ValueError("expected nonempty text")
    if pattern and not re.fullmatch(pattern, value):
        raise ValueError(f"text does not match {pattern}")
    return value


def positive(value, *, integer=False):
    types = (int,) if integer else (int, float)
    if type(value) not in types or value <= 0 or not math.isfinite(value):
        raise ValueError("expected positive limit")
    return value


def strings(value):
    if not isinstance(value, list):
        raise ValueError("expected a list of strings")
    names = []
    seen = set()
    for index, item in enumerate(value):
        try:
            name = string(item)
        except ValueError as exc:
            raise ValueError(f"item [{index}] {exc}") from exc
        if name in seen:
            raise ValueError(f"duplicate entry [{index}] {canonical(name)[:120]}")
        seen.add(name)
        names.append(name)
    return names


def relative(value):
    path = PurePosixPath(string(value))
    if path.is_absolute() or ".." in path.parts or not path.parts or str(path) != value:
        raise ValueError("expected normalized repository-relative path")
    return value


def external(value, checkout, *, directory=False, frozen=None):
    path = Path(string(value))
    resolved = path.resolve(strict=frozen is None)
    if frozen is not None and str(resolved) != frozen:
        raise ValueError("external input path differs from the frozen configuration")
    if not path.is_absolute() or path.is_relative_to(checkout) or resolved.is_relative_to(checkout):
        raise ValueError("expected absolute path outside the checkout")
    if frozen is not None:
        return frozen
    if directory:
        if not resolved.is_dir():
            raise ValueError("expected directory")
    else:
        protected_bytes(resolved)
    return str(resolved)


def profile_paths(profile, checkout, *, frozen=None):
    """Resolve public path identities without opening the native database."""
    shape(profile, "home xdg_data_home xdg_cache_home xdg_state_home database")
    paths = {}
    for name, value in profile.items():
        path = Path(string(value))
        resolved = path.resolve(strict=True)
        if not path.is_absolute() or path.is_relative_to(checkout) or resolved.is_relative_to(checkout):
            raise ValueError(f"runtime.profile.{name} must be absolute and outside the checkout")
        if frozen is not None and str(resolved) != frozen[name]:
            raise ValueError(f"runtime.profile.{name} differs from the frozen path")
        expected = stat.S_ISREG if name == "database" else stat.S_ISDIR
        if not expected(resolved.stat().st_mode):
            raise ValueError(f"runtime.profile.{name} is not an existing {'regular file' if name == 'database' else 'directory'}")
        paths[name] = str(resolved)
    return paths


def process_limits(runtime):
    """Project only mechanical bounds into the legacy process API."""
    bounds = runtime["limits"]
    # Limits requires a finite wait >= request. NativeProcess never uses
    # this field. Only the frozen directed config sets engineering policy.
    return Limits(wait_seconds=bounds.get("request_seconds", Limits.request_seconds),
                  **{k: v for k, v in bounds.items() if k not in {"quiescence_seconds", "wait_seconds"}})


@dataclass(frozen=True)
class DirectedConfig:
    data: dict
    repeat_from: str | None = None
    internal_config: bool = False
    approved_runtime_files: dict | None = None

    @property
    def limits(self):
        return process_limits(self.data["runtime"])

    @classmethod
    def load(cls, path, repository, accepted=None, *, frozen=None):
        try:
            source = external(str(Path(path).absolute()), repository.checkout)
            return cls(_load(unique_json(protected_bytes(source)), repository, accepted, frozen))
        except (OSError, ValueError, TypeError, KeyError, OverflowError, ForksyncError) as exc:
            hold("DIRECTED_CONFIG_INVALID", str(exc), "supply the exact qualified directed configuration")

    @classmethod
    def repeat(cls, repository, store, accepted, latest, target, scope, series=None):
        """Build a new qualification from the accepted run, even after a retired experiment."""
        if not scope or not scope.strip():
            hold("DIRECTED_SCOPE_REQUIRED", "supply --scope for the new target")
        try:
            source = string(accepted["batch_id"], r"b-[0-9a-f]{32}")
            prior = store.batch(source)
            if (not prior or prior["status"] != "accepted" or prior["next_operation"] != "done"
                    or prior["project_id"] != latest["project_id"] or accepted["project_id"] != prior["project_id"]):
                raise ValueError("accepted history is missing or inconsistent")
            auth, details = prior["authority"], prior["details"]
            config = unique_json(canonical(auth["config"]))
            upstream, fork = accepted["accepted_upstream"], accepted["accepted_fork"]
            tree = repository.tree_of(string(fork, OID))
            candidate = details["final_candidate"]
            verify_delivery(repository, config, candidate)
            if (config["endpoint"] != upstream or config["project_id"] != prior["project_id"]
                    or config["destination_branch"] != latest["authority"]["config"]["destination_branch"]
                    or (candidate["commit"], candidate["tree"]) != (fork, tree)):
                raise ValueError("accepted pair differs from the recorded delivery")
            receipt_ref = details["validation_ref"]
            directory = store.root / "receipts" / source
            if Path(receipt_ref["path"]) != directory / (string(receipt_ref["sha256"], SHA256) + ".json"):
                raise ValueError("unexpected retained validation location")
            receipt = unique_json(read_evidence(receipt_ref))
            effect = store.effect(receipt["receipt_id"])
            if (not effect or effect["batch_id"] != source or effect["kind"] != "validation"
                    or effect["status"] != "completed" or effect["intent"]["validation_receipt"] != details["validation_ref"]
                    or effect["intent"]["candidate"] != candidate
                    or receipt != details["last_validation"] or receipt["batch_id"] != source
                    or (receipt["candidate_commit"], receipt["candidate_tree"], receipt["parent"]) != (fork, tree, candidate["parent"])
                    or receipt["execution_complete"] is not True or receipt["writers_reconciled"] is not True
                    or receipt["gaps"] or type(receipt["exit_code"]) is not int):
                raise ValueError("repeat use requires complete accepted evidence for this fork")
            if receipt["exit_code"] != 0:
                review = details.get("final_review") or {}
                manifest = review.get("manifest", {})
                assessment = (review.get("result") or {}).get("validation_assessment")
                if (identity(manifest) != review.get("manifest_sha256")
                        or manifest.get("validation") != receipt_ref or manifest.get("candidate") != details["final_candidate"]
                        or review.get("status") != "succeeded" or (review.get("result") or {}).get("verdict") != "pass"
                        or not isinstance(assessment, str) or not assessment.strip()):
                    raise ValueError("accepted red receipt lacks its exact independent assessment")
                if approval := manifest.get("inherited_red_review"):
                    if (approval != details.get("inherited_red_review") or approval["validation"] != receipt_ref
                            or approval["candidate"] != details["final_candidate"]
                            or approval["authority_sha256"] != prior["authority_sha256"]):
                        raise ValueError("accepted red review authorization differs")
                    read_evidence(approval["comparison"])
                elif not config["validation"]["policy"]["allow_inherited_preexisting"]:
                    raise ValueError("accepted red receipt lacks inherited-red permission")
            archive = receipt["archive"]
            if Path(archive["path"]) != directory / (string(archive["sha256"], SHA256) + ".zip"):
                raise ValueError("unexpected retained archive location")
            reference = dict(archive, id=receipt["receipt_id"], candidate_commit=fork, candidate_tree=tree)
            pair = dict(accepted_upstream=upstream, accepted_fork=fork, endpoint=target)
            qualification = dict(pair, reference_receipt_ids=[reference["id"]], approved_scope=scope)
            config["validation"]["policy"] = dict(reference_receipts=[reference], qualification=qualification,
                                                    allow_inherited_preexisting=False)
            selection = select_series(repository, series, candidate.get("series"))
            if selection:
                config["reference_series"] = selection
            else:
                config.pop("reference_series", None)
            config.update(pair, ultimate_target=target, work_branch=None, skip_implement=False)
            # The new command selects the current packaged instructions. Never inherit a prior exception or note.
            config.pop("instructions", None)
            for change in details["amendments"]:
                config["runtime"][change["role"]] = change["new"]
            data = _load(config, repository, accepted, None, retained=reference)
            for key in ("profile", "executable", "config_dir"):
                if data["runtime"][key] != auth["config"]["runtime"][key]:
                    raise ValueError(f"runtime {key} changed")
            return cls(data, source)
        except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
            hold("DIRECTED_REUSE_INVALID", str(exc), "inspect the accepted inputs or provide an explicit configuration")


def _load(data, repository, accepted, frozen, *, retained=None, allow_deferred=False):
    checkout = repository.checkout
    data = shape(data,
                 "schema_version project_id checkout endpoint destination_branch knowledge validation runtime",
                 "limits accepted_upstream accepted_fork ultimate_target work_branch instructions skip_implement reference_series")
    if "reference_series" in data:
        validate_series(repository, data["reference_series"])
    if type(data["schema_version"]) is not int or data["schema_version"] != 1:
        raise ValueError("unsupported directed configuration version")
    string(data["project_id"], r"[A-Za-z0-9][A-Za-z0-9_.-]*")
    configured_checkout = Path(string(data["checkout"]))
    if not configured_checkout.is_absolute() or configured_checkout.resolve(strict=True) != checkout:
        raise ValueError("configuration checkout differs from locked checkout")
    data["checkout"] = str(checkout)
    data.setdefault("ultimate_target", data["endpoint"])
    for key in ("accepted_upstream", "accepted_fork"):
        if accepted:
            if data.setdefault(key, accepted[key]) != accepted[key]:
                raise ValueError("explicit accepted pair disagrees with the recorded pair")
        string(data.get(key), OID)
    for key in ("endpoint", "ultimate_target"):
        string(data[key], OID)
    data.setdefault("work_branch", None)
    for key in ("destination_branch", "work_branch"):
        if key == "work_branch" and data[key] is None:
            continue
        branch = string(data[key])
        if (branch.startswith(("-", "refs/")) or branch == "HEAD" or
                repository.run(["check-ref-format", f"refs/heads/{branch}"], allowed=(0, 1)).returncode):
            raise ValueError("invalid local branch name")
    if data["work_branch"] == data["destination_branch"]:
        raise ValueError("work and destination branches must differ")
    for value in shape(data["knowledge"], "contract keepers seams").values():
        relative(value)
    validation = shape(data["validation"], "authority recipe policy", "environment timeout_seconds")
    relative(validation["authority"])
    relative(validation["recipe"])
    if not isinstance(validation.setdefault("environment", {}), dict):
        raise ValueError("validation environment must be an object")
    positive(validation.setdefault("timeout_seconds", 7200))
    policy = shape(validation["policy"], "reference_receipts qualification", "allow_inherited_preexisting")
    policy.setdefault("allow_inherited_preexisting", False)
    if type(policy["allow_inherited_preexisting"]) is not bool or not isinstance(policy["reference_receipts"], list):
        raise ValueError("invalid reference policy")
    references = []
    frozen_references = {entry["id"]: entry for entry in
                         frozen["validation"]["policy"]["reference_receipts"]} if frozen else {}
    for entry in policy["reference_receipts"]:
        shape(entry, "id path sha256 candidate_commit candidate_tree")
        references.append(string(entry["id"]))
        for key in ("candidate_commit", "candidate_tree"):
            string(entry[key], OID)
        string(entry["sha256"], SHA256)
        known = frozen_references.get(entry["id"], {})
        # Only an internally selected receipt may live under the checkout's Git directory.
        if entry is not retained:
            entry["path"] = external(entry["path"], checkout, frozen=known.get("path"))
    qualification = shape(policy["qualification"],
                          "accepted_upstream accepted_fork endpoint reference_receipt_ids approved_scope",
                          "endpoint_applicable_reference_ids f0_measurement")
    if "f0_measurement" in qualification:
        prior = (frozen or {}).get("validation", {}).get("policy", {}).get("qualification", {})
        if (qualification["f0_measurement"] != "deferred"
                or not (allow_deferred or prior.get("f0_measurement") == "deferred")
                or references or policy["allow_inherited_preexisting"]):
            raise ValueError("deferring F0 requires approved first-use admission without inherited-red permission")
    for key in ("accepted_upstream", "accepted_fork", "endpoint"):
        if qualification[key] != data[key]:
            raise ValueError("qualification does not match the exact pair and endpoint")
    string(qualification["approved_scope"])
    if sorted(strings(qualification["reference_receipt_ids"])) != sorted(references):
        raise ValueError("reference receipts do not match qualification")
    applicable = strings(qualification.get("endpoint_applicable_reference_ids", []))
    if not set(applicable) <= {entry["id"] for entry in policy["reference_receipts"]
                              if entry["candidate_commit"] == data["ultimate_target"]}:
        raise ValueError("endpoint applicability must identify qualified target receipts")
    normalize_runtime(data["runtime"], checkout, frozen)
    supplied = shape(data.setdefault("instructions", {}), "", "implement accept")
    for role, (_, expected) in INSTRUCTIONS.items():
        # Omitted defaults belong to the original admission, even across upgrades.
        if frozen:
            expected = frozen["instructions"][role]["sha256"]
        instruction = shape(supplied.setdefault(role, {"sha256": expected}), "sha256", "path")
        path_value = instruction.setdefault("path", None)
        if path_value not in (None, "<packaged default>"):
            prior = frozen["instructions"][role]["path"] if frozen else None
            instruction["path"] = external(path_value, checkout, frozen=prior)
        else:
            instruction["path"] = None
        if instruction["sha256"] not in instruction_versions(role):
            raise ValueError("instruction version does not match its approved locator")
    if type(data.setdefault("skip_implement", False)) is not bool:
        raise ValueError("skip_implement must be boolean")
    normalize_limits(data)
    return data


def normalize_runtime(runtime, checkout, frozen=None):
    runtime = shape(runtime, "executable profile config_dir config_files implement accept limits", "shell_action")
    exe = shape(runtime["executable"], "path sha256 version")
    exe["path"] = external(exe["path"], checkout)
    string(exe["sha256"], SHA256)
    string(exe["version"])
    prior_runtime = frozen["runtime"] if frozen else {}
    prior_profile = prior_runtime.get("profile")
    # Recheck the filesystem at effect admission. An exact frozen config can
    # still reconcile a CAS that already happened before a profile path moved.
    if prior_profile is None or runtime["profile"] != prior_profile:
        runtime["profile"] = profile_paths(runtime["profile"], checkout, frozen=prior_profile)
    runtime["config_dir"] = external(runtime["config_dir"], checkout, directory=True,
                                     frozen=prior_runtime.get("config_dir"))
    for name in strings(runtime["config_files"]):
        relative(name)
    if runtime.setdefault("shell_action", "shell") != "shell":
        raise ValueError("directed OpenCode requires the shell permission action")
    for role in INSTRUCTIONS:
        for value in shape(runtime[role], "agent provider_id model_id variant").values():
            string(value)
    native_keys = {field.name for field in fields(Limits)}
    native_limits = shape(runtime["limits"], "quiescence_seconds", " ".join(native_keys))
    wait = native_limits.get("wait_seconds")
    # Before optional caps, omission froze the legacy default numerically.
    # Only that exact default can match omission. Explicit null still drifts.
    if frozen and "wait_seconds" not in native_limits and frozen["runtime"]["limits"]["wait_seconds"] == 1800:
        wait = 1800.0
    runtime["limits"] = {
        **asdict(process_limits(runtime)),
        "wait_seconds": None if wait is None else positive(wait),
        "quiescence_seconds": positive(native_limits["quiescence_seconds"]),
    }


def normalize_limits(data):
    caps = ("max_model_turns", "max_validation_runs", "max_active_seconds")
    budget = shape(data.setdefault("limits", {}), "", " ".join(caps))
    for key in caps:
        if budget.setdefault(key, None) is not None:
            positive(budget[key], integer=key != "max_active_seconds")


def tracked_text(repository, commit, path):
    result = repository.run(["ls-tree", "-z", commit, "--", path]).stdout
    header, _, name = result.removesuffix(b"\0").partition(b"\t")
    if name != path.encode() or not header.startswith((b"100644 blob ", b"100755 blob ")):
        raise ValueError(f"missing regular tracked authority at {path}")
    data = repository.read_blob(header.split()[2].decode())
    if not data.decode("utf-8").strip():
        raise ValueError(f"empty authority at {path}")
    return data


def freeze(config, repository, path, *, store=None):
    from .validation import extract_archive

    values = config.data
    runtime = values["runtime"]
    executable = runtime["executable"]
    verify_executable(executable["path"], expected_sha256=executable["sha256"],
                      expected_version=executable["version"], maintained_roots=(repository.checkout,))
    fork = values["accepted_fork"]
    files_to_freeze = {name: values["knowledge"][key] for key, name in AUTHORITY_FILES.items()}
    files_to_freeze.update({
        "validation-authority.md": values["validation"]["authority"],
        "constitution.md": ".specify/memory/constitution.md",
    })
    if repository.run(["ls-tree", "-z", fork, "--", "AGENTS.md"]).stdout:
        files_to_freeze["AGENTS.md"] = "AGENTS.md"
    documents = {name: write_once(path / name, tracked_text(repository, fork, source))
                 for name, source in files_to_freeze.items()}
    recipe = prepare_validation(repository.checkout, fork, path, values["validation"])
    instructions = {}
    for role in INSTRUCTIONS:
        expected = values["instructions"][role]["sha256"]
        name = instruction_versions(role)[expected]
        supplied = values["instructions"][role]["path"]
        data = protected_bytes(supplied) if supplied else files("forksync.directed").joinpath("instructions", name).read_bytes()
        if digest(data) != expected:
            raise ValueError(f"{role} instructions did not match their frozen digest")
        instructions[role] = write_once(path / name, data)
    runtime_files = {}
    approved_files = getattr(config, "approved_runtime_files", None)
    if approved_files is not None and (
            not isinstance(approved_files, dict)
            or set(runtime["config_files"]) != set(approved_files)):
        raise ValueError("approved runtime configuration file set changed before freeze")
    for name in runtime["config_files"]:
        data = protected_bytes(Path(runtime["config_dir"]) / name)
        checksum = digest(data)
        if approved_files is not None and approved_files.get(name) != checksum:
            raise ValueError(f"approved runtime configuration file changed before freeze: {name}")
        # The exact bytes checked here are the only bytes retained for dispatch.
        runtime_files[name] = write_once(path / "runtime-config" / name, data)
    references = {}
    reference_sources = set()
    for index, reference in enumerate(values["validation"]["policy"]["reference_receipts"]):
        commit = reference["candidate_commit"]
        tree = reference["candidate_tree"]
        if repository.resolve_commit(commit) != commit or repository.tree_of(commit) != tree:
            raise ValueError("qualified reference source identity does not match Git")
        archive = read_evidence(reference)
        observed = extract_archive(archive, commit, tree, historical=True)
        if (observed["gaps"] or not observed["execution_complete"] or not observed["cleanup_verified"]
                or reference["id"] in references):
            raise ValueError("qualified reference is incomplete or duplicated")
        references[reference["id"]] = dict(
            id=reference["id"], candidate_commit=commit, candidate_tree=tree,
            exit_code=observed["exit_code"], execution_complete=observed["execution_complete"],
            cleanup_verified=observed["cleanup_verified"], recipe_sha256=observed["recipe_sha256"],
            archive=write_once(path / f"reference-{index}.zip", archive))
        reference_sources.add(commit)
    deferred = values["validation"]["policy"]["qualification"].get("f0_measurement") == "deferred"
    if deferred:
        if (not config.internal_config or config.repeat_from or references
                or values["validation"]["policy"]["allow_inherited_preexisting"]):
            raise ValueError("invalid deferred F0 authority")
    elif fork not in reference_sources:
        raise ValueError("qualification requires complete F0 evidence")
    # Endpoint evidence is required by material claims and project authority,
    # not by the permission flag alone. The final gate still requires an
    # applicable complete red reference and the exact independent assessment.
    authority = dict(config=values, documents=documents, sources=files_to_freeze, instructions=instructions,
                     report_clarification="fields/1", review_before_validation=True, recipe_evolution=True,
                     recipe=recipe, recipe_metadata_sha256=identity(recipe),
                     runtime_files=runtime_files, references=references, home_memory=False)
    if values.get("reference_series"):
        authority["series_projection"] = True
    if all(instructions[role]["sha256"] == pin for role, (_, pin) in V8_INSTRUCTIONS.items()):
        authority["recipe_operations"] = True
    if deferred:
        # A compact, generated observation, not a receipt or claim of PASS.
        authority["f0_qualification"] = {
            "status": "unmeasured", "commit": fork, "tree": repository.tree_of(fork),
            "recipe_sha256": recipe["sha256"], "exit_code": None,
            "validation_authority_sha256": documents["validation-authority.md"]["sha256"],
            "required_final_exit": 0,
        }
    if config.repeat_from:
        prior = store.batch(config.repeat_from)
        recorded = prior["details"]["last_validation"]
        reference = references[recorded["receipt_id"]]
        if (reference["exit_code"] != recorded["exit_code"] or recipe["sha256"] != recorded["recipe_sha256"]
                or reference["recipe_sha256"] != recipe["sha256"]):
            raise ValueError("accepted recipe or exit differs from its native archive")
        if ({k: v["sha256"] for k, v in runtime_files.items()} !=
                {k: v["sha256"] for k, v in prior["authority"]["runtime_files"].items()}):
            raise ValueError("runtime configuration changed since acceptance")
        authority["repeat_from"] = config.repeat_from
    if config.internal_config:
        # First-update batches were built from locally confirmed settings and
        # evidence; resume uses this frozen copy without an external JSON file.
        authority["internal_config"] = True
    write_once(path / "authority.json", canonical(authority).encode())
    return authority


def verify_originals(authority):
    try:
        recipe = authority["recipe"]
        if identity(recipe) != authority["recipe_metadata_sha256"]:
            raise ValueError("frozen recipe invocation metadata changed")
        verify_validation(recipe)
        original = Path(recipe["argv"][-1]).parent / "authority.json"
        if protected_bytes(original) != canonical(authority).encode():
            raise ValueError("frozen controller authority differs from its original")
        for name in ("documents", "instructions", "runtime_files"):
            for ref in authority[name].values():
                read_evidence(ref)
        for reference in authority["references"].values():
            read_evidence(reference["archive"])
    except (OSError, ValueError) as exc:
        hold("DIRECTED_INPUT_CHANGED", str(exc))
