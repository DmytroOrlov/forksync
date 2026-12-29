"""Run the actual dispatched recipe in a disposable store. Only the native session is scripted."""

import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import unittest
from unittest.mock import patch

from forksync.directed import controller, results
from forksync.directed.config import LOCATOR
from forksync.directed.state import canonical, digest, read_evidence
from forksync.git_engine import GitRepository
from tests.directed.test_readiness import observe
from tests.directed.test_review_evidence import answer, repair_feature
from tests.directed.test_runtime_sources import OUTPUT, PROJECT, QUESTION
from tests.support.directed_fixture import DirectedFixture, implement, review


RECIPE = Path(__file__).with_name("stock_recipe.py").read_bytes()
REGION = {"STORE_REGION": "west coast"}


def operations(state):
    prefix = state["validation_recipe"]["command"]
    return [dict(command=prefix + " check", workdir="store"),
            dict(command=prefix + " check accept", workdir="store", controls=[1]),
            dict(command=prefix + " check refuse", workdir="store", controls=[2])]


def supply(state):
    result, changes = implement(state)
    return dict(result, operations={state["open_findings"][0]["ref"]: operations(state)}), changes


def close(state):
    return review(state, resolved_finding_ids=[state["open_findings"][0]["ref"]])


def finding(state, *, pin=False):
    item = dict(QUESTION, operations=operations(state)) if pin else QUESTION
    return review(state, verdict="findings", findings=[item], missing_evidence=[item["id"]])


def store(f, attempts, environment=REGION):
    repo = f.repository
    os.environ.pop("STORE_REGION", None)  # Restored by DirectedFixture.
    for name, data in PROJECT.items():
        repo.write(name, data)
    repo.write("store/stock.py", b"def order(n, qty): return n - qty if n >= qty else n\n")
    repo.write("validation.py", RECIPE)
    f.f0 = f.config["accepted_fork"] = repo.commit("Preserve stock on refusal")
    archive = Path(subprocess.check_output([sys.executable, "validation.py"], cwd=repo.path, text=True,
                                           env=dict(os.environ, **environment)).strip())
    reference = dict(id="stock", path=str(archive), sha256=digest(archive.read_bytes()),
                     candidate_commit=f.f0, candidate_tree=repo.rev_parse("HEAD^{tree}"))
    f.config["validation"].update(environment=environment, policy=dict(reference_receipts=[reference]))
    # These turns include real local subprocesses, unlike the default scripted reply.
    f.config["runtime"]["limits"]["wait_seconds"] = 60
    f.write_config()
    code, result = f.command("init")
    assert code == 1, result

    def tools():
        state = json.loads((repo.path / LOCATOR).read_text())
        prefix = state["validation_recipe"]["command"]
        assert shlex.split(prefix) == state["validation_recipe"]["argv_prefix"]
        for args in reversed(attempts.get(len(f.native.calls), [])):
            output = execute(f, prefix + " " + args)
            if args.startswith("check"):
                assert "region " + environment.get("STORE_REGION", "default") in output

    f.native.after_post = tools


def stop_before_promotion():
    update = GitRepository.update_ref_cas

    def stop(repository, lock, ref, *args, **kwargs):
        if ref == "refs/heads/destination":
            raise RuntimeError("stop before CAS")
        return update(repository, lock, ref, *args, **kwargs)

    return patch.object(GitRepository, "update_ref_cas", stop)


def execute(f, command, cwd="./store", expected=0):
    run = subprocess.run(command, shell=True, cwd=f.repository.path / cwd, capture_output=True, text=True)
    assert run.returncode == expected, run.stderr
    observe(f, "shell", dict(command=command, workdir=cwd), run.stdout + run.stderr, exit=run.returncode)
    return run.stdout


class RecipeOperations(unittest.TestCase):
    def test_only_the_issued_prefix_is_exempt_from_literal_command_rules(self):
        argv = ["/usr/bin/env", "REGION=west & south", "/opt/python@3.15/bin/python", "/store/ci.py"]
        prefix = shlex.join(argv)
        self.assertTrue(results.direct_command(prefix + " check 'accept'", argv))
        self.assertFalse(results.direct_command(prefix + " check"))
        for command in (prefix, prefix + " check; true", prefix + " check | cat", prefix + " check $(echo x)",
                        prefix + " check && cleanup", prefix.replace("west & south", "east") + " check",
                        "/usr/bin/env REGION=west python check", "env " + prefix + " check"):
            self.assertFalse(results.direct_command(command, argv), command)

    def test_working_declaration_and_protected_execution(self):
        for env in ({}, REGION):
            with self.subTest(env=env), DirectedFixture(conflict=False, skip=True) as f:
                store(f, {2: ["check"], 3: ["check accept", "check refuse"]}, env)

                def assess(state):
                    ref = state["open_findings"][0]["ref"]
                    self.assertIn("W2.1", state["resolution_bases"][ref]["sources"])
                    return answer(state, "current", "Both isolated checks")

                f.native.steps.extend([finding, supply, assess, close])
                code, result = f.command("run")
                self.assertEqual(code, 0, result.get("blocker"))
                self.assertEqual(result["consumption"]["validation_runs"], 1)
                self.assertEqual(f.destination(), result["last_validation"]["candidate_commit"])
                _, working, ready, final = f.batch()["details"]["turns"]
                self.assertNotEqual(working["manifest"]["recipe_argv"][-1], result["last_validation"]["argv"][-1])
                self.assertEqual(final["manifest"]["recipe_argv"], result["last_validation"]["argv"])
                self.assertEqual(list(ready["decision"]["command_indices"].values()), [[0, 1]])
                receipt = json.loads(read_evidence(working["focused_commands"]))
                self.assertIsNone(receipt["source_at_command"])
                self.assertIsNone(receipt["commands"][0]["child_exit_code"])

    def test_relocation_of_pinned_check(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            store(f, {3: ["check"]}, {})
            f.native.steps.extend([lambda s: finding(s, pin=True), repair_feature,
                                   lambda s: answer(s, "current", "Combined check"), close])
            code, result = f.command("run")
            self.assertEqual(code, 0, result.get("blocker"))

    def test_retained_working_check_and_recovery_of_open_finding(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            store(f, {2: ["setup", "check"], 3: ["setup"]})
            f.native.steps.extend([lambda s: finding(s, pin=True), implement,
                                   lambda s: answer(s, "W2.1", "Setup printed both lines"),
                                   lambda s: answer(s, "W2.2", "Actual working check"), close])
            code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VETO_OPEN"))
            self.assertEqual((held["open_findings"], held["consumption"]["validation_runs"]), (1, 0))
            self.assertEqual(f.destination(), f.f0)
            code, done = f.command("resume")
            self.assertEqual(code, 0, done.get("blocker"))
            self.assertEqual((done["open_findings"], done["consumption"]["validation_runs"]), (0, 1))
            self.assertEqual(f.destination(), done["last_validation"]["candidate_commit"])

    def test_changed_source_cannot_use_old_pin_or_stale_result(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            store(f, {1: ["check"], 3: ["check"]})

            def change(state):
                return implement(state, changes={"validation.py": RECIPE + b"\n# new procedure\n"})

            def claim(state):
                ref = state["open_findings"][0]["ref"]
                self.assertNotIn("W1.1", state["witnesses"])
                self.assertEqual(state["resolution_bases"][ref]["operations"], [])
                return answer(state, "current", "Same text on changed source")

            f.native.steps.extend([lambda s: finding(s, pin=True), change, claim])
            code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VETO_OPEN"))
            self.assertEqual((f.destination(), held["consumption"]["validation_runs"]), (f.f0, 0))

    def test_unpinned_repair_needs_fresh_execution_after_recipe_edit(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            store(f, {2: ["check"], 4: ["check"]})

            def change(state):
                result, _ = supply(state)
                return result, {"validation.py": RECIPE + b"\n# new procedure\n"}

            def stale(state):
                self.assertNotIn("W2.1", state["witnesses"])
                ref = state["open_findings"][0]["ref"]
                self.assertEqual(state["resolution_bases"][ref]["operations"], operations(state))
                return answer(state, "W2.1", "Editing turn")

            f.native.steps.extend([finding, change, stale, lambda s: answer(s, "current", "Fresh check"), close])
            code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VETO_OPEN"))
            self.assertEqual((f.destination(), held["consumption"]["validation_runs"]), (f.f0, 0))
            code, done = f.command("resume")
            self.assertEqual(code, 0, done.get("blocker"))
            self.assertNotEqual(done["last_validation"]["recipe_sha256"], digest(RECIPE))
            self.assertEqual(f.destination(), done["last_validation"]["candidate_commit"])

    def test_wrong_invocations_and_recovery_before_cas(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            store(f, {2: ["check"], 5: ["check"]})
            tools = f.native.after_post

            def misleading():
                tools()
                if len(f.native.calls) != 4:
                    return
                state = json.loads((f.repository.path / LOCATOR).read_text())
                argv = state["validation_recipe"]["argv_prefix"]
                prefix = shlex.join(argv)
                other = f.root / "n.py"
                other.write_bytes(RECIPE)
                interpreter = f.root / "python"
                interpreter.symlink_to(sys.executable)
                for command, cwd in [
                    ("cat guide.md", "store"), ("cat previous.log", "store"), (prefix + " setup", "store"),
                    (prefix + " check extra", "store"), (prefix + " check", "."),
                    (prefix.replace("west coast", "east coast") + " check", "store"),
                    (shlex.join([*argv[:-2], str(interpreter), argv[-1], "check"]), "store"),
                    (shlex.join([*argv[:-1], str(other), "check"]), "store"),
                ]:
                    self.assertIn(OUTPUT, execute(f, command, cwd))
                outage = f.root / "offline"
                outage.touch()
                self.assertIn(OUTPUT, execute(f, prefix + " check || true"))
                outage.unlink()

            f.native.after_post = misleading
            f.native.steps.extend([finding, supply, lambda s: answer(s, "scheduled", "Await stock lane"),
                                   lambda s: answer(s, "current", "Lookalikes"), lambda s: answer(s, "current", "Stock")])
            code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VETO_OPEN"))
            self.assertEqual((f.destination(), held["consumption"]["validation_runs"]), (f.f0, 1))
            with stop_before_promotion():
                self.assertEqual(f.command("resume")[0], 6)
            final = f.batch()["details"]["turns"][-1]
            self.assertEqual(final["decision"]["focused_sha256"], final["focused_commands"]["sha256"])
            code, done = f.command("resume")
            self.assertEqual(code, 0, done.get("blocker"))
            self.assertEqual(done["last_validation"], held["last_validation"])
            self.assertEqual((f.destination(), len(f.native.calls)), (done["last_validation"]["candidate_commit"], 5))

    def test_contradiction_after_readiness(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            store(f, {2: ["check"], 3: ["check"]}, {})
            run_tools = f.native.after_post

            def repeat():
                run_tools()
                if len(f.native.calls) == 4:
                    state = json.loads((f.repository.path / LOCATOR).read_text())
                    observe(f, "shell", operations(state)[0], "", interrupted=True)

            f.native.after_post = repeat
            f.native.steps.extend([lambda s: finding(s, pin=True), implement,
                                   lambda s: answer(s, "current", "Combined check"), close, close])
            for action in ("run", "resume"):
                code, result = f.command(action)
                self.assertEqual((code, f.destination()), (3, f.f0), result.get("blocker"))
                self.assertEqual(result["blocker"]["code"], "DIRECTED_VETO_OPEN")
                self.assertEqual(result["consumption"]["validation_runs"], 1)

    def test_real_failed_repeat_invalidates_retained_success_across_resume(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            store(f, {2: ["check"]})
            tools = f.native.after_post

            def repeat():
                tools()
                if len(f.native.calls) == 3:
                    state = json.loads((f.repository.path / LOCATOR).read_text())
                    (f.root / "offline").touch()
                    self.assertIn(OUTPUT, execute(f, operations(state)[0]["command"], expected=7))

            def cite(state):
                question = state["resolution_bases"][state["open_findings"][0]["ref"]]
                self.assertEqual("W2.1" in question["sources"], len(f.native.calls) == 3)
                return answer(state, "W2.1", "Earlier success")

            f.native.after_post = repeat
            f.native.steps.extend([finding, supply, cite, cite])
            for action in ("run", "resume"):
                code, held = f.command(action)
                self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VETO_OPEN"))
                self.assertEqual((f.destination(), held["consumption"]["validation_runs"]), (f.f0, 0))

    def test_unperformed_cas_rechecks_contradiction_even_if_original_gate_missed_it(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            store(f, {2: ["check"], 3: ["check"]})
            tools = f.native.after_post

            def repeat():
                tools()
                if len(f.native.calls) == 4:
                    state = json.loads((f.repository.path / LOCATOR).read_text())
                    observe(f, "shell", operations(state)[0], OUTPUT, exit=0, child_exit_code=9)

            f.native.after_post = repeat
            f.native.steps.extend([finding, supply, lambda s: answer(s, "current", "Both checks"), close])
            match = results.bound_matches

            def miss_repeat(commands, *args, **kwargs):
                # Reverse just the final repeat check until the durable promotion intent exists.
                return match([c for c in commands if not c.get("reported_child_exit_code")], *args, **kwargs)

            with patch.object(results, "bound_matches", miss_repeat), stop_before_promotion():
                code, stopped = f.command("run")
                self.assertEqual(code, 6, stopped.get("blocker"))
            self.assertEqual(f.batch()["next_operation"], "promotion")
            for _ in range(2):
                code, held = f.command("resume")
                self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VETO_OPEN"))
                self.assertEqual(held["pending_effect"]["kind"], "promotion")
                self.assertEqual((f.destination(), len(f.native.calls)), (f.f0, 4))
                self.assertEqual(held["consumption"]["validation_runs"], 1)

    def test_reversal_frozen_v8_keeps_literal_commands(self):
        # Remove only the new admission marker. The same genuine invocation
        # fails as on the starting revision, even under the upgraded reader.
        freeze = controller.freeze

        def original(config, repository, directory):
            authority = freeze(config, repository, directory)
            del authority["recipe_operations"]
            (directory / "authority.json").write_text(canonical(authority))
            return authority

        with DirectedFixture(conflict=False, skip=True) as f:
            with patch.object(controller, "freeze", original):
                store(f, {2: ["check"]})
            f.native.steps.extend([finding, supply])
            code, held = f.command("resume")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_RESULT_INCOMPLETE"))
            self.assertIn("direct foreground command", held["blocker"]["message"])
            self.assertEqual((f.destination(), held["consumption"]["validation_runs"]), (f.f0, 0))
