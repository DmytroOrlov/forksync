"""Disposable directed repositories and factual validation archives."""

from contextlib import ExitStack, contextmanager
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

from forksync import cli
from forksync.directed import native, results
from forksync.directed.config import LOCATOR
from forksync.directed.settings import settings_core_from_config
from forksync.directed.state import DirectedStore, canonical, digest, identity, write_once
from forksync.git_engine import GitRepository
from forksync.outcomes import Hold
from forksync.runtime.native import observe_process
from forksync.store import RepositoryLock
from tests.support.git_fixture import DisposableRepository


CASE_IDENTITIES = [{"file": "unit.test.ts", "name": name} for name in ("first", "second", "third")]
RETIREMENT_AUTHORITY = "The upstream legacy adapter and its third test may retire when the adapter is removed."


def build_directed_repository(repository: DisposableRepository, *, conflict=True, agents=True):
    repository.write(".gitignore", b"node_modules/\n")
    repository.write("feature.txt", b"base\n")
    for name in ("contract", "keepers", "seams", "validation"):
        repository.write(f"docs/{name}.md", f"# Fixture {name}\n".encode())
        repository.write(f"docs/fork/{name}.md", f"# Fixture {name}\n".encode())
    repository.write("docs/contract.md", f"# Fixture contract\n{RETIREMENT_AUTHORITY}\n".encode())
    repository.write("docs/validation.md", b"# Fixture validation\nNative recipe owns its lanes.\n")
    repository.write("docs/fork/contract.md", f"# Fixture contract\n{RETIREMENT_AUTHORITY}\n".encode())
    repository.write("docs/fork/validation.md", b"# Fixture validation\nNative recipe owns its lanes.\n")
    repository.write(".specify/memory/constitution.md", b"# Fixture constitution\n")
    repository.write("script/n.py", Path(__file__).with_name("directed_recipe.py").read_bytes())
    if agents:
        repository.write("AGENTS.md", b"# Fixture instructions\n")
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

    deadline_seconds = 1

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

    def running_jobs(self, session_id, **kwargs):
        return []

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
        return {"info": self.sessions[session_id], "messages": self.history[session_id]}

    def prompt(self, session_id, *, text, message_id, metadata, delivery, resume, **kwargs):
        assert delivery == "steer" and resume is True
        assert metadata["forksync_request_hash"] == digest(text.encode())
        user = dict(type="user", id=message_id, sessionID=session_id, metadata=metadata, text=text)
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
    if "review_ref" in state:
        receipt = state.get("latest_validation")
        assessment = ("Unit witnesses exercise the integrated fork behavior and cleanup on the candidate."
                      if not receipt or receipt["exit_code"] == 0 else None)
        # Default scripted questions are source comparisons. Runtime witnesses
        # and veto resolutions always require an explicit scripted assessment.
        if changes.get("verdict", "pass") == "pass" and state.get("resolution_bases"):
            changes.setdefault("resolutions", {
                key: (dict(basis="candidate", explanation="The repaired fixture source retains the fork line.")
                      if "candidate" in choices else
                      dict(basis="rejected", explanation="No additional obligation in the fixture contract."))
                for key, choices in state["resolution_bases"].items()
                if "candidate" in choices or "rejected" in choices})
        return dict(review_ref=state["review_ref"], purpose=state["review_purpose"], verdict="pass",
                    findings=[], missing_evidence=[], resolved_finding_ids=[], knowledge_proposals={},
                    validation_assessment=assessment) | changes
    return dict(results.ACCEPT, purpose=state["review_purpose"],
                verdict="pass", candidate_commit=candidate["commit"], candidate_tree=candidate["tree"],
                findings=[], validation_assessment=None) | changes


def readiness(state):
    """Approve a complete candidate for one controller run in the scripted session."""
    assert state["review_purpose"] == "readiness"
    retry = state.get("validation_retry")
    check = {"retry_check": next(iter(retry["checks"]))} if retry and retry.get("checks") else {}
    return review(state, **check, resolved_finding_ids=[item["id"] for item in state["open_findings"]],
                  validation_assessment="The focused check exercised the failed lane." if retry else
                  "The fixture delta and focused witnesses cover the conflict. The full unit profile is due.")


@contextmanager
def quiet_telegram():
    """Strip operator settings before the CLI or any child captures the environment."""
    with patch.dict(os.environ):
        os.environ.pop("TELEGRAM", None)
        os.environ.pop("TELEGRAM_CHAT_ID", None)
        yield


class DirectedFixture:
    server_script = "import sys; db=open(sys.argv[1]); print(1,flush=True); sys.stdin.buffer.read()"

    def __init__(self, *, conflict=True, skip=False, agents=True, observe_database=False, real_native=False):
        # Unwind even when construction fails before the caller can enter the fixture.
        with ExitStack() as setup:
            setup.enter_context(quiet_telegram())
            self.stack = setup
            self._prepare(conflict, skip, agents, observe_database, real_native)
            self.stack = setup.pop_all()

    def _prepare(self, conflict, skip, agents, observe_database, real_native):
        self.repository = DisposableRepository()
        self.stack.callback(self.repository.close)
        self.u0, self.f0, self.endpoint, self.target = build_directed_repository(
            self.repository, conflict=conflict, agents=agents)
        self.native = ScriptedNative(self.repository)
        self.native_processes = {}
        self.root = self.repository.root
        self.profile = self.root / "profile.json"
        selected_profile = self.root / "selected-native-profile"
        selected_profile.mkdir()
        native_profile = {key: str(selected_profile / name) for key, name in (
            ("home", "home"), ("xdg_data_home", "data"), ("xdg_cache_home", "cache"),
            ("xdg_state_home", "state"), ("database", "native.db"),
        )}
        for key, path in native_profile.items():
            if key == "database":
                Path(path).write_bytes(b"opaque native state\n")
            else:
                Path(path).mkdir()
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
                         profile=native_profile,
                         config_dir=str(self.root), config_files=[], shell_action="shell",
                         implement=dict(agent="build", provider_id="fixture", model_id="editor", variant="max"),
                         accept=dict(agent="plan", provider_id="fixture", model_id="reviewer", variant="max"),
                         limits=dict(quiescence_seconds=0.1, wait_seconds=4, request_seconds=1)),
            limits=dict(max_model_turns=8, max_validation_runs=5), skip_implement=skip,
        )
        self.write_profile()
        self.frozen_references()
        self.write_config()
        os.environ["FORKSYNC_STATE"] = str(self.root / "legacy.db")
        if real_native:
            return
        self.stack.enter_context(patch.object(native, "launch_profile", return_value=self.config["runtime"]["profile"]))
        self.stack.enter_context(patch.object(native, "verify_listener"))
        self.stack.enter_context(patch.object(native, "start_client", side_effect=self.start_client))
        self.stack.enter_context(patch.object(native, "reattach", return_value=self.native))
        self.stack.enter_context(patch.object(native, "stop_client", side_effect=self.stop_client))
        self.stack.enter_context(patch.object(native, "session_cursors", side_effect=self.session_cursors))
        if not observe_database:
            self.stack.enter_context(patch.object(native, "verify_database_binding"))

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.stack.close()

    def session_cursors(self, database, sessions):
        return dict(sessions={sid: dict(seq=identity(self.native.history[sid]),
                                        last=self.native.history[sid][-1]["id"] if self.native.history[sid] else None)
                              for sid in sessions})

    def start_client(self, controller, effect, *, recover):
        enclosing = effect["intent"]
        nested = "reopen" in enclosing
        intent = enclosing["reopen"] if nested else enclosing
        if "runtime" in intent:
            return self.native, intent["runtime"]
        process = subprocess.Popen([sys.executable, "-c", self.server_script, intent["database"]],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                   start_new_session=True)
        assert process.stdout.readline() == b'1\n'
        process.stdout.close()
        self.native_processes[process.pid] = process
        self.stack.callback(self.stop_process, process)
        observed = observe_process(process.pid)
        record = dict(root=intent["root"], database=intent["database"], pid=process.pid,
                      owner_uid=observed.owner_uid, process_start=observed.process_start,
                      executable_realpath=str(observed.executable_realpath), port=4242,
                      launch_sha256=digest(intent["root"].encode()))
        if nested:
            record.update(launch_directory=str(Path(intent["root"]) / intent["generation"]),
                          launch_sha256=digest(intent["generation"].encode()))
        elif intent.get("previous_runtime"):
            record.update(launch_directory=str(Path(intent["root"]) / effect["effect_id"]),
                          launch_sha256=digest(effect["effect_id"].encode()))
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
        if not (directory / "stop.json").exists():
            native.ensure_quiet(self.native, sessions, 1)
            native.verify_runtime_writers(record)
        write_once(directory / "stop.json", canonical(request).encode())
        process = self.native_processes[record["pid"]]
        self.stop_process(process)
        if native.process_group_absent(record["pid"]):
            write_once(directory / "stopped.json", canonical(dict(
                request, status="closed", exit_code=process.returncode, process_start=record["process_start"],
            )).encode())

        if not native.runtime_stopped(record, sessions):
            raise Hold("missing fixture shutdown", code="DIRECTED_RUNTIME_SHUTDOWN_UNKNOWN", stage="fixture")

    def retain_settings(self, *, source=None):
        """Seed this checkout's approved fixture runtime and recipe environment."""
        runtime = self.config["runtime"]
        files = {name: digest((Path(runtime["config_dir"]) / name).read_bytes())
                 for name in runtime["config_files"]}
        record = {"schema_version": 1, "settings": settings_core_from_config(self.config), "config_files": files}
        if source:
            record["source"] = source
        layout = GitRepository.open(self.repository.path).layout
        with RepositoryLock.acquire(self.repository.path) as lock, DirectedStore(layout, lock=lock) as journal:
            journal.local_set("settings", record)

    def interactive_profile(self):
        profile = self.config["runtime"]["profile"]
        return patch.dict(os.environ, HOME=profile["home"], OPENCODE_DB=profile["database"],
                          FIXTURE_PROFILE=str(self.profile),
                          **{key.upper(): value for key, value in profile.items() if key.startswith("xdg_")})

    def write_profile(self, **patches):
        self.profile.write_text(canonical(dict(identities=CASE_IDENTITIES) | patches))

    def write_config(self, *, omit_pair=False):
        args = self.config
        args["validation"]["policy"]["qualification"] = {
            key: args[key] for key in ("accepted_upstream", "accepted_fork", "endpoint")
        } | {"approved_scope": "all fixture obligations",
             "reference_receipt_ids": [item["id"] for item in args["validation"]["policy"]["reference_receipts"]]}
        output = {key: value for key, value in args.items() if not omit_pair or key not in ("accepted_upstream", "accepted_fork")}
        self.config_path.write_text(canonical(output))

    def command(self, name, *args):
        stdout = StringIO()
        command = ["directed", name, "--checkout", str(self.repository.path), "--json", *args]
        if name not in ("status", "interrupt", "retire"):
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

    def frozen_references(self, *failures, selections=None, recipe_suffix=b""):
        prior = self.repository.text("branch", "--show-current")
        references = []
        try:
            sources = [("f0", "accepted_fork"), ("endpoint", "endpoint")]
            if selections and "target" in selections:
                sources.append(("target", "ultimate_target"))
            for name, key in sources:
                source = self.config[key]
                self.write_profile(failures=failures, identities=selections[name] if selections else CASE_IDENTITIES)
                self.repository.git("switch", "--detach", source)
                # The project-run authority comes from F0, where the fixture recipe is tracked.
                recipe = self.root / "reference-recipe.py"
                recipe.write_bytes(Path(__file__).with_name("directed_recipe.py").read_bytes() + recipe_suffix)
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
