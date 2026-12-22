import json
from pathlib import Path
import subprocess
import sys
import unittest

from forksync.directed.git_evidence import git_evidence
from forksync.directed.state import read_evidence
from forksync.git_engine import GitRepository
from tests.support.directed_fixture import DirectedFixture, implement, readiness, review
from tests.support.git_fixture import DisposableRepository


class GitEvidenceTests(unittest.TestCase):
    def test_parallel_consumer_and_replaced_check_in_one_pass(self):
        with DirectedFixture(conflict=False) as fixture:
            repo = fixture.repository
            repo.write("docs/seams.md", b"### Colour\n| paint | `script/n.py` |\n")
            old = "checks/colour.spec.py"
            repo.write(old, b"assert 0 <= 3 < 4\nassert not 0 <= 4 < 4\n")
            fork = repo.commit("add a private check outside the topic map")
            repo.switch("renderer", create_from=fixture.endpoint)
            guide = "renderer/AGENTS.md"
            repo.write(guide, b"Rendering\n")
            repo.write("renderer/new.py", b"def valid(n): return n in range(4)\n")
            endpoint = repo.commit("add a parallel renderer")
            repo.write("later/new.py", b"# future\n")
            target = repo.commit("future work")
            repo.switch("main")
            fixture.config.update(accepted_fork=fork, endpoint=endpoint, ultimate_target=target)
            fixture.frozen_references()
            fixture.write_config()
            code, result = fixture.command("init")
            self.assertEqual(code, 1, result)

            def inspect(state, commit):
                lines = Path(state["git_evidence"]).read_text().splitlines()
                self.assertEqual(json.loads(lines[0]), dict(U0=fixture.u0, F0=fork, E=endpoint, C=commit))
                rows = [json.loads(line) for line in lines if line.startswith("[")]
                self.assertIn(["renderer", [2, 0, 0]], rows)
                self.assertNotIn(["later", [1, 0, 0]], rows)
                self.assertIn(["Colour", "script/n.py", [repo.rev_parse(fork + ":script/n.py")] * 4], rows)
                self.assertIn([old, [None, repo.rev_parse(fork + ":" + old), None,
                                     None if state["final_candidate"] else repo.rev_parse(fork + ":" + old)]], rows)
                return rows

            def replace(state):
                inspect(state, state["current_checkpoint"])
                repo.remove(old)
                return implement(state, changes={
                    guide: b"Rendering\nOnly four colours are available.\n",
                    "renderer/test_palette.py": b"from new import valid\nassert valid(3) and not valid(4)\n",
                })

            def assess(state):
                commit = state["final_candidate"]["commit"]
                rows = inspect(state, commit)
                self.assertIn([guide, [None, None, repo.rev_parse(endpoint + ":" + guide),
                                       repo.rev_parse(commit + ":" + guide)]], rows)
                self.assertIn("+Only four colours", repo.text("diff", endpoint, commit, "--", guide))
                if state["review_purpose"] == "readiness":
                    subprocess.run([sys.executable, "-B", "renderer/test_palette.py"], cwd=repo.path, check=True)
                    return readiness(state)
                return review(state)

            fixture.native.steps.extend([replace, assess, assess])
            code, result = fixture.command("run")
            self.assertEqual(code, 0, result.get("blocker"))
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            first, ready, final = fixture.batch()["details"]["turns"]
            self.assertNotEqual(first["visible"]["git-evidence.txt"], ready["visible"]["git-evidence.txt"])
            self.assertEqual(ready["visible"]["git-evidence.txt"], final["visible"]["git-evidence.txt"])
            for turn in (first, ready, final):
                self.assertIn(b"git_evidence", read_evidence(turn["prompt"]))

    def test_existing_directory_replaced_without_topic_hints(self):
        with DisposableRepository() as repo:
            repo.write("engine/old", b"v1")
            base = repo.commit("original engine")
            for number in range(500):
                repo.write(f"copies/{number}", b"copy")
            repo.write("z/last.test.py", b"assert True")
            fork = repo.commit("private checks after a large unrelated delta")
            repo.switch("replacement", create_from=base)
            repo.remove("engine/old")
            repo.write("engine/new", b"v2")
            endpoint = repo.commit("replace the engine")
            pins = dict(U0=base, F0=fork, E=endpoint, C=endpoint)
            view = git_evidence(GitRepository.open(repo.path), pins, "").decode()
            self.assertIn('["engine",[1,1,0]]', view)
            self.assertIn('["z/last.test.py",[null,', view)
            self.assertRegex(view, r"Fork changes omitted: [1-9]")
            self.assertLess(len(view), 64 * 1024)

    def test_topic_order_and_fork_documents_cannot_hide_shared_paths(self):
        with DisposableRepository() as repo:
            early = [f"first/entry-{i:03}.py" for i in range(110)]
            for path in early:
                repo.write(path, b"original")
            shared = "z/runtime.py"
            check = "z/runtime.test.py"
            repo.write(shared, b"before\n")
            repo.write(check, b"old assertion\n")
            base = repo.commit("two independent areas")
            repeated = [f"first/{i:03}.test.py" for i in range(130)]
            for path in repeated:
                repo.write(path, b"retained check")
            for i in range(320):
                repo.write(f"specs/{i:03}/plan.md", b"notes")
            repo.write(shared, b"fork version\n")
            repo.write(check, b"fork assertion\n")
            fork = repo.commit("change the second area alongside a large set of notes")
            repo.switch("upstream", create_from=base)
            repo.write(shared, b"upstream version\n")
            endpoint = repo.commit("upstream edits the shared path")
            repo.write(shared, b"combined version\n")
            for path in repeated:
                repo.write(path, b"retained check")
            added = "z/replacement/integration/renderer/combined_authority_and_recovery.test.py"
            repo.write(added, b"new check")
            candidate = repo.commit("resolve shared code and add many checks")

            seams = "### First\n" + "".join(f"| entry | `{path}` |\n" for path in early)
            seams += f"### Second\n| runtime | `{shared}` |\n"
            pins = dict(U0=base, F0=fork, E=endpoint, C=candidate)
            view = git_evidence(GitRepository.open(repo.path), pins, seams)
            self.assertLess(len(view), 64 * 1024)
            rows = [json.loads(line) for line in view.splitlines() if line.startswith(b"[")]
            with self.subTest("late topic"):
                self.assertIn(["Second", shared, [repo.rev_parse(f"{rev}:{shared}") for rev in pins.values()]], rows)
            with self.subTest("shared path in the fork delta"):
                self.assertTrue(any(row[-2] == shared for row in rows))
            with self.subTest("earlier assertion outside the map"):
                self.assertTrue(any(row[0] == check for row in rows))
            with self.subTest("new candidate assertion ahead of duplicate rows"):
                self.assertTrue(any(row[0] == added for row in rows))

    def test_noisy_split_before_and_after_repair(self):
        with DisposableRepository() as repo:
            owners = ["client/http.rs", "composer/view.rs", "model/preview.rs"]
            children = ["client/http/native.rs", "composer/view/build.rs", "model/preview/search.rs"]
            shared = owners + [f"services/runner/step{i}.ts" for i in range(61)]
            old, moved = "checks/old.spec.ts", "elsewhere/new.spec.ts"
            for path in shared + [old, "client/gone.rs"]:
                repo.write(path, path.encode())
            base = repo.commit("base")
            private = [f"private/tests/check{i:03}.ts" for i in range(602)]
            for path in shared + private:
                repo.write(path, b"fork")
            fork = repo.commit("666 fork changes")
            repo.switch("endpoint", create_from=base)
            repo.remove(old)
            repo.remove("client/gone.rs")
            repo.write(moved, old.encode())
            repo.write("new/gone.rs", b"client/gone.rs")
            for path in shared + children + ["app/AGENTS.md"]:
                repo.write(path, b"upstream")
            for i in range(1136):
                repo.write(f"aaa/generated/{i}/item.rs", b"noise")
            endpoint = repo.commit("1208 upstream changes")
            for path in shared + private:
                repo.write(path, b"draft")
            draft = repo.commit("unrepaired")
            extra = "workspace/servers/health/probe.rs"
            for path in children[:2] + [extra]:
                repo.write(path, b"repair")
            repaired = repo.commit("repair")
            repo.write("future/solution.rs", b"later")
            future = repo.commit("outside the comparison")
            seams = "### S1\n" + "".join(f"| name | `{p}` |\n" for p in shared[:35] + ["client/gone.rs"])
            seams += "### S5\n| other | `services/runner/step0.ts` |\n"
            git = GitRepository.open(repo.path)
            for checkpoint in (draft, repaired):
                pins = dict(U0=base, F0=fork, E=endpoint, C=checkpoint)
                view = git_evidence(git, pins, seams)
                self.assertEqual(view, git_evidence(git, pins, seams))
                self.assertLess(len(view), 64 * 1024)
                self.assertNotIn(future.encode(), view)
                self.assertNotIn(b"future", view)
                rows = [json.loads(line) for line in view.splitlines() if line.startswith(b"[")]
                files = [row for row in rows if len(row[-1]) == 4]
                by_path = {row[-2]: row for row in files}
                total = 1810 + int(checkpoint == repaired)
                self.assertIn(f"Distinct files omitted: {total - len(by_path)}".encode(), view)
                self.assertIn(b"Shared changes omitted: 0", view)
                self.assertLess(len(view), 49505)
                self.assertEqual(len(files), len(by_path))
                self.assertTrue(set(shared) <= by_path.keys())
                self.assertEqual(by_path[shared[3]][0], ["S1", "S5"])
                for path in children + [old, moved, "client/gone.rs", "new/gone.rs", "app/AGENTS.md"]:
                    self.assertIn(path.encode(), view[:32768])
                    self.assertIn(path, by_path)
                for path in children:
                    self.assertEqual(by_path[path][-1], [None, None, repo.rev_parse(endpoint + ":" + path),
                                                        repo.rev_parse(checkpoint + ":" + path)])
                self.assertEqual(extra in by_path, checkpoint == repaired)
