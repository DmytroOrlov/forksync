"""Disposable directed repositories and factual validation archives."""

from contextlib import ExitStack
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

from forksync import cli
from forksync.directed import native, results
from forksync.directed.config import DirectedConfig, LOCATOR
from forksync.directed.state import canonical, digest, identity, write_once
from forksync.git_engine import GitRepository
from forksync.outcomes import Hold
from forksync.runtime.native import observe_process
from tests.support.git_fixture import DisposableRepository


CASE_IDENTITIES = [{"file": "unit.test.ts", "name": name} for name in ("first", "second", "third")]
APPROVED_EXCLUSIONS = [{"id": "excluded-native", "command_id": "unit",
                        "test_identity": {"file": "excluded.test.ts", "name": "approved exclusion"}}]
RETIREMENT_AUTHORITY = "The upstream legacy adapter and its third test may retire when the adapter is removed."


def build_directed_repository(repository: DisposableRepository, *, conflict=True, agents=True, profile_skips=()):
    repository.write(".gitignore", b"node_modules/\n")
    repository.write("feature.txt", b"base\n")
    for name in ("contract", "keepers", "seams", "validation"):
        repository.write(f"docs/{name}.md", f"# Fixture {name}\n".encode())
    repository.write("docs/contract.md", f"# Fixture contract\n{RETIREMENT_AUTHORITY}\n".encode())
    profile = dict(commands={"unit": dict(kind="bun", skips=list(profile_skips))}, setup=[], exclusions=APPROVED_EXCLUSIONS, tools={})
    repository.write("docs/validation.md", ("# Fixture validation\n```forksync-validation-profile\n"
                     + canonical(profile) + "\n```\n").encode())
    if agents:
        repository.write("AGENTS.md", b"# Fixture instructions\n")
    repository.write(".specify/memory/constitution.md", b"# Fixture constitution\n")
    repository.write("validation.py", Path(__file__).with_name("directed_recipe.py").read_bytes())
    upstream = repository.commit("accepted upstream")
    repository.switch("upstream", create_from=upstream)
    repository.write("feature.txt" if conflict else "upstream.txt", b"upstream\n")
    endpoint = repository.commit("selected endpoint")
    repository.write("next.txt", b"next\n")
    target = repository.commit("ultimate target")
    repository.switch("main")
    repository.write("feature.txt", b"fork\n")
    fork = repository.commit("accepted fork")
    return upstream, fork, endpoint, target


class ScriptedNative:
    """Session API fixture with actual terminal message correlation and worktree writes."""

    def __init__(self, repository):
        self.repository = repository
        self.sessions = {}
        self.history = {}
        self.steps = []
        self.calls = []
        self.active = {}
        self.delayed = None
        self.ack_loss = None
        self.after_create = None
        self.after_post = None
        self.after_export = None
        self.interrupts = 0

    def wait_for_model(self, *args, **kwargs):
        return None

    def create_session(self, *, session_id, agent, model, location, permissions):
        result = dict(id=session_id, agent=agent, model=model, location={"directory": str(location)}, permissions=permissions)
        self.sessions[session_id] = result
        self.history[session_id] = []
        if self.after_create:
            self.after_create()
        return result

    def get_session(self, session_id, **kwargs):
        return self.sessions[session_id]

    def active_sessions(self, **kwargs):
        return self.active

    def inbox(self, session_id, **kwargs):
        return []

    def pending_permissions(self, session_id, **kwargs):
        return []

    def wait(self, session_id, **kwargs):
        return 204

    def messages(self, session_id, **kwargs):
        return list(self.history[session_id])

    def interrupt(self, session_id, **kwargs):
        self.interrupts += 1
        return True

    def export_session(self, session_id):
        if self.after_export:
            self.after_export()
        return {"session": self.sessions[session_id], "messages": self.history[session_id]}

    def prompt(self, session_id, *, text, message_id, metadata, delivery, resume, **kwargs):
        assert delivery == "steer" and resume is True
        assert metadata["forksync_request_hash"] == digest(text.encode())
        user = dict(type="user", id=message_id, sessionID=session_id, metadata=metadata)
        self.calls.append(user)
        state = json.loads((self.repository.path / LOCATOR).read_text())
        step = self.steps.pop(0)

        def admit():
            reply = step(state)
            if isinstance(reply, tuple):
                result, changes = reply
            else:
                result, changes = reply, {}
            content = []
            for index, (path, data) in enumerate(changes.items()):
                self.repository.write(path, data)
                content.append({"type": "tool", "id": f"tool-{index}", "name": "write",
                                "state": {"status": "completed", "input": {"path": path, "content": data.decode()}}})
            if isinstance(result, dict):
                result = "\x60\x60\x60json\n" + canonical(result) + "\n\x60\x60\x60"
            if result is not None:
                content.append({"type": "text", "text": result})
            session = self.sessions[session_id]
            self.history[session_id].extend([
                user, dict(type="assistant", id=f"assistant-{message_id}", time={"completed": 1}, finish="stop",
                           agent=session["agent"], model=session["model"], content=content),
                dict(type="idle", id=f"idle-{message_id}", outcome="succeeded"),
            ])

        loss, self.ack_loss = self.ack_loss, None
        if loss == "delayed":
            self.delayed = admit
        else:
            admit()
        if self.after_post:
            self.after_post()
        if loss:
            raise Hold("fixture lost acknowledgement", code="FIXTURE_LOST_ACK", stage="fixture")
        return user


def implement(state, *, changes=None, addressed=None, status="ready_for_acceptance"):
    return (dict(results.IMPLEMENT, status=status, summary="Fixture implementation",
                 findings_addressed=addressed if addressed is not None else [item["id"] for item in state["open_findings"]]),
            changes or {})


def review(state, **changes):
    candidate = state["final_candidate"]
    return dict(results.ACCEPT, purpose=state["review_purpose"], scope=state["review_scope"],
                verdict="pass", candidate_commit=candidate["commit"], candidate_tree=candidate["tree"],
                findings=[], validation_dispositions=[], coverage_dispositions=[]) | changes


class DirectedFixture:
    def __init__(self, *, conflict=True, skip=False, agents=True, profile_skips=()):
        self.repository = DisposableRepository()
        self.stack = ExitStack()
        self.stack.callback(self.repository.close)
        self.u0, self.f0, self.endpoint, self.target = build_directed_repository(
            self.repository, conflict=conflict, agents=agents, profile_skips=profile_skips)
        self.native = ScriptedNative(self.repository)
        self.native_processes = {}
        self.root = self.repository.root
        self.profile = self.root / "profile.json"
        self.config_path = self.root / "directed.json"
        self.executable = self.root / "fake-native"
        self.executable.write_text("#!/bin/sh\nprintf '9.8.7\\n'\n")
        self.executable.chmod(0o700)
        self.config = dict(
            schema_version=1, project_id="fixture", checkout=str(self.repository.path),
            accepted_fork=self.f0, accepted_upstream=self.u0, endpoint=self.endpoint, ultimate_target=self.target,
            destination_branch="destination", knowledge={name: f"docs/{name}.md" for name in ("contract", "keepers", "seams")},
            validation=dict(authority="docs/validation.md", recipe="validation.py",
                            environment={"FIXTURE_PROFILE": str(self.profile)}, timeout_seconds=20,
                            policy=dict(allow_inherited_preexisting=True, reference_receipts=[], qualification={})),
            runtime=dict(executable=dict(path=str(self.executable), sha256=digest(self.executable.read_bytes()), version="9.8.7"),
                         config_dir=str(self.root), config_files=[], auth_file=None, shell_action="shell",
                         implement=dict(agent="build", provider_id="fixture", model_id="editor", variant="max"),
                         accept=dict(agent="plan", provider_id="fixture", model_id="reviewer", variant="max"),
                         limits=dict(quiescence_seconds=0.1, wait_seconds=4, request_seconds=1)),
            limits=dict(max_model_turns=8, max_validation_runs=5), skip_implement=skip,
        )
        self.write_profile()
        self.frozen_references()
        self.write_config()
        self.stack.enter_context(patch.object(native, "start_client", side_effect=self.start_client))
        self.stack.enter_context(patch.object(native, "reattach", return_value=self.native))
        self.stack.enter_context(patch.object(native, "stop_client", side_effect=self.stop_client))
        self.stack.enter_context(patch.dict(os.environ, {"FORKSYNC_STATE": str(self.root / "legacy.db")}))

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.stack.close()

    def start_client(self, controller, effect, *, recover):
        enclosing = effect["intent"]
        nested = "reopen" in enclosing
        intent = enclosing["reopen"] if nested else enclosing
        if "runtime" in intent:
            return self.native, intent["runtime"]
        process = subprocess.Popen([sys.executable, "-c", "import sys; sys.stdin.buffer.read()"],
                                   stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                   start_new_session=True)
        self.native_processes[process.pid] = process
        self.stack.callback(self.stop_process, process)
        observed = observe_process(process.pid)
        record = dict(root=intent["root"], database=intent["database"], pid=process.pid,
                      owner_uid=observed.owner_uid, process_start=observed.process_start,
                      launch_sha256=digest(intent["root"].encode()))
        if nested:
            record.update(launch_directory=str(Path(intent["root"]) / intent["generation"]),
                          launch_sha256=digest(intent["generation"].encode()))
        updated = dict(intent, runtime=record)
        controller.store.amend_intent(effect, dict(enclosing, reopen=updated) if nested else updated)
        return self.native, record

    @staticmethod
    def stop_process(process):
        if process.stdin and not process.stdin.closed:
            process.stdin.close()
        process.wait(timeout=5)

    def stop_client(self, record, limits, sessions=()):
        if native.runtime_stopped(record, sessions):
            return
        directory = Path(record.get("launch_directory", record["root"]))
        request = dict(pid=record["pid"], launch_sha256=record["launch_sha256"], sessions=sorted(sessions))
        native.ensure_quiet(self.native, sessions, 1)
        native.verify_runtime_writers(record)
        write_once(directory / "stop.json", canonical(request).encode())
        process = self.native_processes[record["pid"]]
        self.stop_process(process)
        if native.process_group_absent(record["pid"]):
            write_once(directory / "stopped.json", canonical(dict(
                request, status="closed", exit_code=process.returncode, process_start=record["process_start"],
            )).encode())

    def write_profile(self, **patches):
        self.profile.write_text(canonical(dict(identities=CASE_IDENTITIES, exclusions=APPROVED_EXCLUSIONS) | patches))

    def write_config(self, *, omit_pair=False):
        args = self.config
        args["validation"]["policy"]["qualification"] = {
            key: args[key] for key in ("accepted_upstream", "accepted_fork", "endpoint")
        } | {"approved_scope": "all fixture obligations",
             "reference_receipt_ids": [item["id"] for item in args["validation"]["policy"]["reference_receipts"]]}
        output = {key: value for key, value in args.items() if not omit_pair or key not in ("accepted_upstream", "accepted_fork")}
        self.config_path.write_text(canonical(output))
        repository = GitRepository.open(self.repository.path)
        config = DirectedConfig.load(self.config_path, repository, args if omit_pair else None)
        self.qualify_runtime(config.data)

    def qualify_runtime(self, config):
        repository = GitRepository.open(self.repository.path)
        authority = dict(config=config, runtime_files={}, auth_sha256=None)
        checks = {name: "pass" for name in (
            "executable", "server_info", "models", "session_create_implement", "session_create_accept",
            "prompt_roundtrip_implement", "prompt_roundtrip_accept", "interrupt_quiescence", "export",
        )}
        receipt = dict(status="pass", checks=checks, binding=native.runtime_binding(authority),
                       adapter_protocol=native.ADAPTER_PROTOCOL)
        write_once(native.probe_qualification_file(repository.layout, authority), canonical(receipt).encode())

    def command(self, name, *args):
        stdout = StringIO()
        command = ["directed", name, "--checkout", str(self.repository.path), "--json", *args]
        if name not in ("status", "interrupt"):
            command.extend(["--config", str(self.config_path)])
        with patch("sys.stdout", stdout):
            exit_code = cli.main(command)
        return exit_code, json.loads(stdout.getvalue())

    def destination(self):
        return self.repository.text("rev-parse", "refs/heads/destination")

    def batch(self):
        from forksync.directed.state import DirectedStore
        with DirectedStore(GitRepository.open(self.repository.path).layout) as store:
            return store.batch()

    def frozen_references(self, *failures, selections=None, skips=None):
        prior = self.repository.text("branch", "--show-current")
        references = []
        try:
            sources = [("f0", "accepted_fork"), ("endpoint", "endpoint")]
            if selections and "target" in selections:
                sources.append(("target", "ultimate_target"))
            for name, key in sources:
                source = self.config[key]
                self.write_profile(failures=failures, identities=selections[name] if selections else CASE_IDENTITIES,
                                   **({"skips": skips} if skips is not None else {}))
                self.repository.git("switch", "--detach", source)
                # The project-run authority comes from F0, where the fixture recipe is tracked.
                recipe = self.root / "reference-recipe.py"
                recipe.write_bytes(Path(__file__).with_name("directed_recipe.py").read_bytes())
                run = subprocess.run([sys.executable, str(recipe)], cwd=self.repository.path,
                                     env=dict(os.environ, FIXTURE_PROFILE=str(self.profile)), capture_output=True, text=True)
                if run.returncode != int(bool(failures)):
                    raise AssertionError(run.stderr)
                archive = Path(run.stdout.strip())
                references.append(dict(id=name, path=str(archive), sha256=digest(archive.read_bytes()),
                                       candidate_commit=source, candidate_tree=self.repository.rev_parse("HEAD^{tree}")))
        finally:
            self.repository.switch(prior)
        self.config["validation"]["policy"]["reference_receipts"] = references

    def reference(self, *failures):
        self.frozen_references(*failures)
        self.write_config()
