"""Public controller, real disposable project commands, scripted native messages."""
import shlex
import subprocess
import unittest
from unittest.mock import patch

from forksync.directed import config

from tests.directed.test_findings_loop import FINDING
from tests.directed.test_readiness import observe
from tests.directed.test_review_evidence import AFTER, BEFORE, PROFILE_LINES, RUNTIME, answer, repair_feature
from tests.support.directed_fixture import DirectedFixture, implement, review


LINES = ["stock accepted remaining=0", "stock refused remaining=1"]
OUTPUT = "\n".join(LINES) + "\n"
QUESTION = dict(FINDING, runtime=True, owner="store/stock.py", observations=LINES,
                requirement="Never overdraw stock", evidence="A rejected order consumed stock",
                required_outcome="Leave stock unchanged on refusal",
                decisive_verification="Check both exact depletion and refusal")
PROJECT = {
    "store/stock.py": b"def order(n, qty): return n - qty\n",
    "store/guide.md": OUTPUT.encode(),
    "store/previous.log": OUTPUT.encode(),
    "store/check.py": b"""import sys
from stock import order
print('checking', sys.argv)
if 'refuse' not in sys.argv:
    assert order(2, 2) == 0
    print('stock accepted remaining=0')
if 'accept' not in sys.argv:
    assert order(1, 2) == 1
    print('stock refused remaining=1')
""",
}
GROUP = "python3 -B check.py"
YES, NO = GROUP + " accept", GROUP + " refuse"
DOC, LOG = "cat guide.md", "cat previous.log"


OPERATIONS = [dict(command=GROUP, workdir="store"), dict(command=YES, workdir="store", controls=[1]),
              dict(command=NO, workdir="store", controls=[2])]


class RuntimeSources(unittest.TestCase):
    def exercise(self, commands, accepted, *, broken=False):
        with DirectedFixture(conflict=False) as f:
            self.assertEqual(f.command("init")[0], 1)

            def tools():
                if len(f.native.calls) != 4:
                    return
                cwd = f.repository.path / "store"
                self.assertEqual(f.repository.text("show", "HEAD:store/guide.md"), OUTPUT.strip())
                for command in reversed(commands):
                    run = subprocess.run(shlex.split(command), cwd=cwd, capture_output=True, text=True)
                    self.assertEqual(run.returncode, int(broken and command == NO))
                    observe(f, "shell", dict(command=command, workdir="./store"), run.stdout + run.stderr,
                            exit=run.returncode, cwd=str(cwd))

            def repair(state):
                body = "n - qty" if broken else "n - qty if n >= qty else n"
                return implement(state, changes={"store/stock.py": f"def order(n, qty):\n    return {body}\n".encode()})

            f.native.after_post = tools
            f.native.steps.extend([lambda s: implement(s, changes=PROJECT),
                                   lambda s: review(s, verdict="findings",
                                                    findings=[dict(QUESTION, operations=OPERATIONS)]),
                                   repair,
                                   lambda s: answer(s, "current", "Exact depletion and refusal observed"),
                                   lambda s: review(s, resolved_finding_ids=[s["open_findings"][0]["ref"]])])
            code, result = f.command("run")
            self.assertEqual(code, 0 if accepted else 3, result.get("blocker"))
            self.assertEqual(result["consumption"]["validation_runs"], int(accepted))
            self.assertEqual(result["consumption"]["turns"], 4 + int(accepted))
            self.assertEqual(len(f.native.calls), 4 + int(accepted))
            if accepted:
                decision = f.batch()["details"]["turns"][3]["decision"]
                indices, = decision["command_indices"].values()
                self.assertEqual(indices, [next(i for i, cmd in enumerate(commands) if cmd in (GROUP, isolated))
                                           for isolated in (YES, NO)])
                self.assertNotEqual(f.destination(), f.f0)
                self.assertEqual(f.destination(), result["last_validation"]["candidate_commit"])
            else:
                self.assertEqual(result["blocker"]["code"], "DIRECTED_VETO_OPEN")
                self.assertEqual(f.destination(), f.f0)

    def test_collisions(self):
        for commands, accepted in [([DOC], False), ([LOG], False), ([DOC, NO], False),
                                   ([DOC, YES, NO], True), ([GROUP, YES, NO], True),
                                   ([GROUP], True), ([YES, NO], True), ([GROUP, GROUP], True)]:
            with self.subTest(commands=commands):
                self.exercise(commands, accepted, broken=commands == [DOC, NO])

    def test_retained_read_is_ineligible_even_when_the_check_prints_the_same_lines(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)

            def supply(state):
                result, changes = implement(state)
                ref = state["open_findings"][0]["ref"]
                return dict(result, operations={ref: OPERATIONS}), changes

            def tools():
                if len(f.native.calls) == 2:
                    for command in (GROUP, LOG):
                        observe(f, "shell", dict(command=command, workdir="store"), OUTPUT, exit=0)

            def cite(state, key):
                question = state["resolution_bases"][state["open_findings"][0]["ref"]]
                self.assertEqual(question["operations"], OPERATIONS)
                self.assertIn(key, question["sources"])
                return answer(state, key, "Both controls recorded")

            f.native.after_post = tools
            f.native.steps.extend([lambda s: review(s, verdict="findings", findings=[QUESTION],
                                                   missing_evidence=[QUESTION["id"]]), supply,
                                   lambda s: cite(s, "W2.1"), lambda s: cite(s, "W2.2"),
                                   lambda s: review(s, resolved_finding_ids=[s["open_findings"][0]["ref"]])])
            code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VETO_OPEN"))
            self.assertEqual((f.destination(), held["consumption"]["validation_runs"]), (f.f0, 0))
            code, done = f.command("resume")
            self.assertEqual(code, 0, done.get("blocker"))
            self.assertEqual(done["consumption"]["validation_runs"], 1)
            self.assertEqual(f.destination(), done["last_validation"]["candidate_commit"])

    def test_retained_success_cannot_mask_a_failed_repeat_at_closure(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)
            finding = dict(QUESTION, operations=[dict(command=GROUP)])

            def tools():
                if len(f.native.calls) in (2, 3):
                    observe(f, "shell", dict(command=GROUP), OUTPUT, exit=int(len(f.native.calls) == 3))

            f.native.after_post = tools
            f.native.steps.extend([lambda s: review(s, verdict="findings", findings=[finding],
                                                   missing_evidence=[finding["id"]]), implement,
                                   lambda s: answer(s, "W2.1", "Earlier observation"),
                                   lambda s: review(s, resolved_finding_ids=[s["open_findings"][0]["ref"]])])
            code, held = f.command("run")
            self.assertEqual((code, (held.get("blocker") or {}).get("code")), (3, "DIRECTED_VETO_OPEN"))
            self.assertEqual((f.destination(), held["consumption"]["validation_runs"]), (f.f0, 0))

    def test_two_successful_lanes_with_identical_logs_only_the_pinned_lane_qualifies(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            f.write_profile(identities=[dict(file="probe", name=line) for line in (BEFORE, AFTER)],
                            setup_commands=[["probe", ["check"]], ["report", ["show"]]])
            self.assertEqual(f.command("init")[0], 1)
            finding = dict(RUNTIME, observations=PROFILE_LINES, operations=[{"lane": "probe"}])
            f.native.steps.extend([lambda s: review(s, verdict="findings", findings=[finding]), repair_feature,
                                   lambda s: answer(s, "scheduled", "Wait for probe"),
                                   lambda s: answer(s, "lane:report", "Both lines"),
                                   lambda s: answer(s, "lane:probe", "Both controls")])
            code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VETO_OPEN"))
            self.assertEqual((f.destination(), held["consumption"]["validation_runs"]), (f.f0, 1))
            code, done = f.command("resume")
            self.assertEqual(code, 0, done.get("blocker"))
            self.assertEqual(done["last_validation"], held["last_validation"])
            self.assertEqual(done["consumption"]["validation_runs"], 1)
            self.assertEqual(f.destination(), done["last_validation"]["candidate_commit"])

    def test_implementation_cannot_replace_the_pinned_operation(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)
            finding = dict(QUESTION, operations=OPERATIONS)

            def replace(state):
                result, edits = repair_feature(state)
                ref = next(i["ref"] for i in state["open_findings"] if i.get("operations"))
                return dict(result, operations={ref: [dict(command=LOG, workdir="store")]}), edits

            f.native.steps.extend([lambda s: review(s, verdict="findings", findings=[finding, RUNTIME]), replace])
            code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_RESULT_INCOMPLETE"))
            self.assertEqual((f.destination(), held["consumption"]["validation_runs"]), (f.f0, 0))

    def test_v7_duplicate_rejection_survives_upgrade_and_correction(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            with patch.object(config, "INSTRUCTIONS", config.V7_INSTRUCTIONS):
                self.assertEqual(f.command("init")[0], 1)

            def tools():
                for _ in range({3: 2, 4: 1}.get(len(f.native.calls), 0)):
                    observe(f, "shell", dict(command=GROUP), OUTPUT, exit=0)

            f.native.after_post = tools
            f.native.steps.extend([lambda s: review(s, verdict="findings", findings=[QUESTION]), repair_feature,
                                   lambda s: answer(s, "current", "Repeated"), lambda s: answer(s, "current", "Single"),
                                   lambda s: review(s, resolved_finding_ids=[s["open_findings"][0]["ref"]])])
            code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VETO_OPEN"))
            self.assertEqual((f.destination(), held["consumption"]["validation_runs"]), (f.f0, 0))
            rejected = f.batch()["details"]["turns"][2]
            self.assertEqual(rejected["result_schema_version"], "forksync-accept-result/5")
            self.assertIsNone(rejected["result"])
            code, done = f.command("resume")
            self.assertEqual(code, 0, done.get("blocker"))
            self.assertEqual(f.batch()["details"]["turns"][2], rejected)
            self.assertEqual(f.destination(), done["last_validation"]["candidate_commit"])


# Constructed tool messages using the published invocation shapes. No product execution.
KIT = "--quick bash ../../.cache/fork-observations/native-admission/run.sh"
SILENT, STALL = KIT + " --only silent", KIT + " --only stall"
DESKTOP = "packages/desktop"
KIT_LINES = ["kit silent recovered requests=2", "kit stall refused requests=1 spare=unused"]
KIT_OUTPUT = "\n".join(KIT_LINES)
KIT_OPS = [dict(command=KIT, workdir=DESKTOP), dict(command=SILENT, workdir=DESKTOP, controls=[1]),
           dict(command=STALL, workdir=DESKTOP, controls=[2])]


class NativeAdmissionExamples(unittest.TestCase):
    def exercise(self, attempts, *, accept=False, operations=KIT_OPS, supply=False):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)

            def issued(state, entries):
                prefix = state["validation_recipe"]["command"]
                return [dict(op, command=prefix + " " + op["command"]) for op in entries]

            def ask(state):
                finding = dict(RUNTIME, observations=KIT_LINES)
                if operations:
                    finding["operations"] = issued(state, operations)
                return review(state, verdict="findings", findings=[finding])

            def repair(state):
                result, changes = repair_feature(state)
                if supply:
                    result["operations"] = {state["open_findings"][0]["ref"]: issued(state, KIT_OPS)}
                return result, changes

            def assess(state):
                turn = len(f.native.calls) - 3

                def tools():
                    for args, output, meta in reversed(attempts[turn]):
                        command = state["validation_recipe"]["command"] + " " + args
                        observe(f, "shell", dict(command=command, workdir="./" + DESKTOP),
                                f"elapsed={turn + 1}ms\n{output}\n", **({"exit": 0} | meta))
                    f.native.after_post = None

                f.native.after_post = tools
                return answer(state, "current", "Both barriers reached")

            f.native.steps.extend([ask, repair, *([assess] * len(attempts))])
            f.native.steps.append(lambda s: review(s, resolved_finding_ids=[s["open_findings"][0]["ref"]]))
            for i in range(len(attempts)):
                code, result = f.command("resume" if i else "run")
                if accept and i == len(attempts) - 1:
                    self.assertEqual(code, 0, result.get("blocker"))
                    self.assertEqual(f.destination(), result["last_validation"]["candidate_commit"])
                    self.assertEqual(result["consumption"]["validation_runs"], 1)
                else:
                    self.assertEqual((code, result["blocker"]["code"]), (3, "DIRECTED_VETO_OPEN"))
                    self.assertEqual((f.destination(), result["consumption"]["validation_runs"]), (f.f0, 0))

    def test_interruption_and_reversal(self):
        self.exercise([[(KIT, KIT_LINES[0], {"exit": 130}), (STALL, KIT_LINES[1], {})],
                       [(SILENT, KIT_LINES[0], {}), (STALL, "requests=2", {"exit": 1, "child_exit_code": 101})]])

    def test_lost_output_timeout_and_conflicting_repeats(self):
        self.exercise([[(KIT, KIT_OUTPUT, {"truncated": True})],
                       [(KIT, KIT_OUTPUT, {}), (KIT, KIT_OUTPUT, {"timeout": True})]])

    def test_wrong_directory_and_wrong_control(self):
        self.exercise([[(KIT, KIT_OUTPUT, {"cwd": "other"})], [(SILENT, KIT_OUTPUT, {})]])

    def test_compile_then_equivalent_spelling_after_repair(self):
        self.exercise([[("compile", KIT_OUTPUT, {})],
                       [(KIT.replace("--quick", "  '--quick'"), KIT_OUTPUT, {})]],
                      accept=True, operations=None, supply=True)

    def test_missing_operation_cannot_be_chosen_at_closure(self):
        self.exercise([[(KIT, KIT_OUTPUT, {})]], operations=None)

    def test_isolated_and_combined_with_diagnostics(self):
        self.exercise([[(SILENT, KIT_LINES[0], {}), (STALL, KIT_LINES[1], {}), (KIT, KIT_OUTPUT, {})]], accept=True)
