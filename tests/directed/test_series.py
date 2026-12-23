"""Public delivery through disposable clones with scripted native decisions."""

from collections import Counter
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from forksync.directed import controller
from forksync.directed.series import reconstruct, verify_delivery
from forksync.directed.state import DirectedStore, canonical
from forksync.git_engine import GitRepository
from forksync.outcomes import Hold
from forksync.store import RepositoryLock
from tests.directed.test_repeat import command
from tests.support.directed_fixture import DirectedFixture, build_directed_repository, implement, readiness, review


CORRECTED = "35da09bf207faae0124e794c4da0a8fb76ffb416"
MISPLACED = ("6103092b259606a936a1087c626b3e91bc4cd6db", "09702da476804856bcf381d68b2b5254044299bf")
SCRIPTS = ["packages/cli/script/" + name + ".ts" for name in ("native-matrix", "service-smoke-process", "service-smoke")]
PACKAGE = "packages/ai/package.json"


def opencode_objects(repo):
    # Only the disposable repository is writable. Never execute product code.
    objects = Path(os.environ["FORKSYNC_SERIES_OBJECTS"]).resolve(strict=True)
    (repo.path / ".git/objects/info/alternates").write_text(str(objects) + "\n")


def raw_identity(repo, oid):
    header, message = repo.git("cat-file", "commit", oid).stdout.split(b"\n\n", 1)
    return next(line for line in header.split(b"\n") if line.startswith(b"author ")), message


def assigned(state, owners, **kwargs):
    result, changes = implement(state, **kwargs)
    return dict(result, owners=owners), changes


class SeriesTests(unittest.TestCase):
    def assert_delivery(self, f, endpoint, refs, tip):
        repo = f.repository
        details = f.batch()["details"]
        commits = repo.text("rev-list", "--reverse", endpoint + ".." + tip).split()
        self.assertEqual(len(commits), len(refs))
        self.assertEqual(details["final_candidate"]["series"], commits)
        for previous, oid, original in zip([endpoint, *commits[:-1]], commits, refs, strict=True):
            self.assertEqual(repo.text("show", "-s", "--format=%P", oid), previous)
            self.assertEqual(raw_identity(repo, oid), raw_identity(repo, original))
        tree = repo.rev_parse(tip + "^{tree}")
        self.assertEqual(tree, details["checkpoints"][-1]["tree"])
        receipt = details["last_validation"]
        self.assertEqual((receipt["candidate_commit"], receipt["candidate_tree"], receipt["parent"]),
                         (tip, tree, repo.rev_parse(tip + "^")))
        ready, final = details["turns"][-2:]
        self.assertEqual(ready["purpose"], "readiness")
        self.assertEqual(ready["candidate"], final["candidate"])
        self.assertEqual(final["candidate"]["commit"], tip)
        self.assertEqual(final["manifest"]["validation"], details["validation_ref"])
        self.assertNotEqual(final["session_id"], details["turns"][0]["session_id"])
        self.assertEqual(f.destination(), tip)
        return commits

    def test_series_input_echo_preserves_assignments_and_original_report(self):
        with DirectedFixture(conflict=False) as f:
            repo = f.repository
            for name in ("reader", "writer", "metrics", "policy"):
                repo.write(name, b"feature\n")
                fork = repo.commit(name)
            refs = repo.text("rev-list", "--reverse", f.u0 + ".." + fork).split()
            f.retain_settings()
            owners = {f"new/{i}.txt": 3 if i < 4 else 4 for i in range(11)}

            def migrate(state):
                self.assertEqual(state["previous_owners"], {})
                value, edits = assigned(state, owners, changes={p: b"new\n" for p in owners})
                return dict(value, previous_owners={}), edits

            f.native.steps.extend([migrate, readiness, review])
            code, result = command(f, "run", "--target", f.endpoint, "--destination", "destination", "--yes")
            self.assertEqual(code, 0, result)
            series = self.assert_delivery(f, f.endpoint, refs, result["accepted_fork"])
            first, _, _ = f.batch()["details"]["turns"]
            self.assertIn('"previous_owners":{}', Path(first["report"]["path"]).read_text())
            self.assertNotIn("previous_owners", first["result"])
            self.assertEqual(first["decision"]["ignored_input_echo"], "previous_owners")
            self.assertEqual(first["result"]["owners"], owners)
            self.assertEqual((len(f.native.calls), result["consumption"]["validation_runs"]), (3, 1))
            for slot in (3, 4):
                paths = repo.text("diff", "--name-only", series[slot-2], series[slot-1], "--", "new")
                self.assertEqual(set(paths.splitlines()), {p for p, n in owners.items() if n == slot})

    def test_compact_confirmation_retains_summary_ownership_and_review_question(self):
        with DirectedFixture(conflict=False) as f:
            repo = f.repository
            for name in ("reader", "writer", "metrics", "policy"):
                repo.write(name, b"feature\n")
                fork = repo.commit(name)
            refs = repo.text("rev-list", "--reverse", f.u0 + ".." + fork).split()
            f.retain_settings()
            owners = {f"new/{i}.txt": 3 if i < 4 else 4 for i in range(11)}
            summary = "x" * 1677 + "."
            notes = {"seams": "Check both transport paths."}
            reply = dict(status="ready_for_acceptance", remaining_obligations=[])

            def migrate(state):
                value, edits = assigned(state, owners, changes={p: b"new\n" for p in owners})
                return dict(value, previous_owners={}, summary=summary, remaining_obligations="",
                            knowledge_proposals=notes), edits

            f.native.steps.extend([migrate, lambda s: reply, readiness, review])
            code, result = command(f, "run", "--target", f.endpoint, "--destination", "destination", "--yes")
            self.assertEqual(code, 0, result)
            self.assert_delivery(f, f.endpoint, refs, result["accepted_fork"])
            first, confirmed, ready, final = f.batch()["details"]["turns"]
            self.assertIsNone(first["result"])
            self.assertEqual(confirmed["manifest"]["report_fields"]["source_sha256"], first["observation"]["sha256"])
            self.assertEqual(confirmed["manifest"]["report_fields"]["requested"], {"remaining_obligations": []})
            self.assertIn(canonical(reply), f.native.calls[1]["text"])
            self.assertNotIn(summary, Path(confirmed["report"]["path"]).read_text())
            self.assertEqual(confirmed["result"]["summary"], summary)
            self.assertEqual(confirmed["result"]["owners"], owners)
            self.assertNotIn("previous_owners", confirmed["result"])
            self.assertEqual(confirmed["result"]["knowledge_proposals"], notes)
            self.assertIn("K1", ready["manifest"]["resolution_bases"])
            self.assertEqual((len(f.native.calls), result["consumption"]["validation_runs"]), (4, 1))

    def test_overlap_recovery_and_next_update(self):
        with DirectedFixture(conflict=False) as f:
            repo = f.repository
            repo.write("feature.txt", b"fork\nsecond\n")
            second = repo.commit("Support a second format")
            repo.write("tools/read", b"\0binary\xff")
            (repo.path / "tools/read").chmod(0o755)
            third = repo.commit("Install reader")
            header = repo.git("cat-file", "commit", third).stdout.split(b"\n\n")[0]
            header = header.replace(raw_identity(repo, third)[0], b"author A Reader <a@example.org> 1647813051 -0330")
            raw = header + b"\n\nInstall reader\n\n\xff details\n\nTested-by: B <b@example.org>"
            reference = repo.git("hash-object", "-t", "commit", "-w", "--stdin", input_bytes=raw).stdout.decode().strip()
            refs = [f.f0, second, reference]
            f.config.update(accepted_fork=third, reference_series=refs)
            f.frozen_references()
            f.write_config()
            self.assertEqual(f.command("init")[0], 1)
            f.config["reference_series"] = refs[::-1]
            f.write_config()
            self.assertEqual(f.command("run")[0], 3)
            self.assertFalse(f.native.calls)
            f.config["reference_series"] = refs
            f.write_config()

            def classify(state):
                self.assertEqual(state["reference_series"], refs)
                self.assertEqual(state["needs_owners"], {"feature.txt": [1, 2], "test_reader.py": []})
                return assigned(state, {"feature.txt": [[1, 1, 2]], "test_reader.py": 3})

            f.native.steps.extend([
                lambda state: implement(state, changes={"feature.txt": b"adapted\nsecond\n",
                                                        "test_reader.py": b"assert True\n"}),
                classify, readiness, review])
            original = GitRepository.write_object
            written = []

            def interrupt(repository, lock, kind, data):
                oid = original(repository, lock, kind, data)
                if kind == "commit":
                    written.append(oid)
                    if len(written) == 2:
                        raise Hold("simulated stop", code="SIMULATED_STOP", stage="shape")
                return oid

            with patch.object(GitRepository, "write_object", interrupt):
                code, result = f.command("run")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "SIMULATED_STOP")
            self.assertEqual(f.destination(), third)
            self.assertEqual(result["consumption"]["validation_runs"], 0)
            self.assertEqual(len(f.native.calls), 2)
            self.assertEqual(repo.rev_parse("HEAD"), f.batch()["details"]["checkpoints"][-1]["commit"])
            code, result = f.command("resume")
            self.assertEqual(code, 0, result)
            tip = result["accepted_fork"]
            delivered = self.assert_delivery(f, f.endpoint, refs, tip)
            self.assertEqual(delivered[:2], written)
            self.assertEqual(repo.text("show", delivered[0] + ":feature.txt"), "adapted")
            self.assertEqual(repo.text("show", delivered[1] + ":feature.txt"), "adapted\nsecond")
            self.assertEqual(repo.text("diff", "--name-only", delivered[1], tip), "test_reader.py\ntools/read")
            self.assertTrue(repo.text("ls-tree", tip, "tools/read").startswith("100755 blob "))
            self.assertEqual(repo.git("show", tip + ":tools/read").stdout, b"\0binary\xff")
            self.assertEqual(result["accepted_upstream"], f.endpoint)
            f.native.steps.extend([implement, readiness, review])
            code, repeat = command(f, "run", "--target", f.target, "--yes")
            self.assertEqual(code, 0, repeat)
            config = f.batch()["authority"]["config"]
            self.assertEqual((config["accepted_upstream"], config["accepted_fork"]), (f.endpoint, tip))
            self.assertEqual(config["reference_series"], delivered)
            self.assert_delivery(f, f.target, delivered, repeat["accepted_fork"])

    def test_existing_approval_retains_its_explicit_ownership_rules(self):
        freeze = controller.freeze

        def previous(config, repository, directory):
            authority = freeze(config, repository, directory)
            del authority["series_projection"]
            (directory / "authority.json").write_text(canonical(authority))
            return authority

        with DirectedFixture(conflict=False) as f:
            repo = f.repository
            repo.write("chart", b"data\n")
            repo.write("guide", b"guide\n")
            second = repo.commit("Chart and guide")
            f.config.update(accepted_fork=second, reference_series=[f.f0, second])
            f.frozen_references()
            f.write_config()
            with patch.object(controller, "freeze", previous):
                self.assertEqual(f.command("init")[0], 1)
            f.native.steps.extend([lambda state: assigned(state, {"guide": 1}), readiness, review])
            code, result = f.command("resume")
            self.assertEqual(code, 0, result)
            first, tip = self.assert_delivery(f, f.endpoint, [f.f0, second], result["accepted_fork"])
            self.assertEqual(repo.text("diff", "--name-only", first, tip), "chart")

    def test_clean_projection_and_changed_responsibility(self):
        # Two changes in reverse file order. Upstream independently edits
        # the middle. A legacy entry point is rewritten for the new backend.
        def library(repo, **kwargs):
            repo.write("settings", b"top\na\nb\nc\nbottom\n")
            base, _, _, _ = build_directed_repository(repo, **kwargs)
            repo.write("settings", b"top\na\nb\nc\nfast\n")
            repo.write("dispatch", b"use legacy reader\n")
            repo.commit("Reader")
            repo.write("settings", b"backend\na\nb\nc\nfast\n")
            fork = repo.commit("Backend")
            repo.switch("upstream")
            repo.write("settings", b"top\na\nupstream\nc\nbottom\n")
            repo.write("registry", b"Backends must register dispatch. Reader hooks are removed.\n")
            endpoint = repo.commit("Replace reader hooks with backend registration")
            repo.switch("main")
            return base, fork, endpoint, endpoint

        with patch("tests.support.directed_fixture.build_directed_repository", library), DirectedFixture(conflict=False) as f:
            repo = f.repository
            f.retain_settings()

            def migrate(state):
                self.assertEqual(state["needs_owners"], {})
                result, changes = assigned(state, {"feature.txt": 3, "settings": [[2, 2], [3, 3]], "dispatch": 3},
                                           changes={"dispatch": b"use backend registry\n"})
                result["summary"] = "Backend now owns registration and dispatch instead of the legacy reader."
                return result, changes

            f.native.steps.extend([migrate, readiness, review])
            code, result = command(f, "run", "--target", f.endpoint, "--destination", "destination", "--yes")
            self.assertEqual(code, 0, result)
            refs = repo.text("rev-list", "--reverse", f.u0 + ".." + f.f0).split()
            first, second, last = self.assert_delivery(f, f.endpoint, refs, result["accepted_fork"])
            self.assertEqual(repo.text("diff", "--name-only", f.endpoint, first), "feature.txt")
            self.assertEqual(repo.text("diff", "--name-only", first, second), "settings")
            self.assertEqual(repo.text("show", second + ":settings"), "top\na\nupstream\nc\nfast")
            self.assertEqual(repo.text("show", last + ":settings"), "backend\na\nupstream\nc\nfast")
            self.assertEqual(repo.text("show", last + ":dispatch"), "use backend registry")
            self.assertEqual((len(f.native.calls), result["consumption"]["validation_runs"]), (3, 1))

    def test_conflicted_prefix_needs_owners_even_with_a_clean_final_merge(self):
        def conflicting(repo, **kwargs):
            repo.write("shared", b"old\nseparator\nbase\n")
            base, _, _, _ = build_directed_repository(repo, **kwargs)
            repo.write("shared", b"temporary\nseparator\nbase\n")
            repo.write("reader", b"reader\n")
            repo.commit("Reader with temporary setting")
            for i in range(4):
                repo.write(f"adapter-{i}", b"enabled\n")
                repo.commit(f"Adapter {i}")
            repo.write("shared", b"old\nseparator\nnew\n")
            fork = repo.commit("New default without temporary setting")
            repo.switch("upstream")
            repo.write("shared", b"upstream\nseparator\nbase\n")
            endpoint = repo.commit("Upstream setting")
            repo.switch("main")
            return base, fork, endpoint, endpoint

        with patch("tests.support.directed_fixture.build_directed_repository", conflicting), DirectedFixture(conflict=False) as f:
            repo = f.repository
            f.retain_settings()

            def resolve(state):
                self.assertTrue(state["draft"]["clean"])
                self.assertEqual(state["needs_owners"], {"shared": [2, 7]})
                return assigned(state, {"shared": 7})

            f.native.steps.extend([resolve, readiness, review])
            code, result = command(f, "run", "--target", f.endpoint, "--destination", "destination", "--yes")
            self.assertEqual(code, 0, result)
            refs = repo.text("rev-list", "--reverse", f.u0 + ".." + f.f0).split()
            commits = self.assert_delivery(f, f.endpoint, refs, result["accepted_fork"])
            for oid in commits[:-1]:
                self.assertEqual(repo.rev_parse(oid + ":shared"), repo.rev_parse(f.endpoint + ":shared"))
            self.assertEqual(repo.text("show", commits[-1] + ":shared"), "upstream\nseparator\nnew")

    def test_new_document_policy_finding_precedes_validation(self):
        with DirectedFixture(conflict=False) as f:
            repo = f.repository
            policy = "Ship all new fork guides in the first commit."
            repo.write("docs/contract.md", (policy + "\n").encode())
            documentation = repo.commit("Fork guide policy")
            repo.write("chart", b"data\n")
            fork = repo.commit("Add chart")
            refs = [documentation, f.f0, fork]
            f.config.update(accepted_fork=fork, reference_series=refs)
            f.frozen_references()
            f.write_config()
            self.assertEqual(f.command("init")[0], 1)
            path = "docs/fork/new-guide.md"
            rejected = []

            def inspect(state):
                self.assertEqual(state["review_purpose"], "readiness")
                self.assertIn(policy, Path(state["authority"]["fork-contract.md"]).read_text())
                candidate = state["final_candidate"]
                rejected.append(candidate)
                self.assertIn(path, repo.text("diff", "--name-only", *candidate["series"][:2]).splitlines())
                self.assertEqual(f.destination(), fork)
                self.assertEqual(f.batch()["details"]["consumption"]["validation_runs"], 0)
                return review(state, verdict="findings", findings=[dict(
                    id="guide", requirement=policy, owner="documentation", evidence="new guide in second commit",
                    required_outcome="move guide to first", decisive_verification="inspect both diffs", blocking=True)])

            f.native.steps.extend([
                lambda s: assigned(s, {path: 2}, changes={path: b"New guide\n"}), inspect,
                lambda s: assigned(s, {path: 1}), readiness,
                lambda s: review(s, resolved_finding_ids=[item["id"] for item in s["open_findings"]])])
            code, result = f.command("run")
            self.assertEqual(code, 0, result)
            first, _, tip = self.assert_delivery(f, f.endpoint, refs, result["accepted_fork"])
            self.assertEqual(repo.text("show", first + ":" + path), "New guide")
            self.assertEqual(repo.rev_parse(tip + "^{tree}"), rejected[0]["tree"])
            self.assertNotEqual(tip, rejected[0]["commit"])
            self.assertEqual(result["consumption"]["validation_runs"], 1)

    def test_same_tree_reassignment_requires_fresh_qualification(self):
        with DirectedFixture(conflict=False) as f:
            repo = f.repository
            repo.write("chart", b"v1\n")
            second = repo.commit("Add chart")
            f.config.update(accepted_fork=second, reference_series=[f.f0, second])
            f.frozen_references()
            f.write_config()
            self.assertEqual(f.command("init")[0], 1)
            rejected = []

            def wrong_owner(state):
                rejected.append(state["final_candidate"])
                self.assertEqual(f.destination(), second)
                return review(state, verdict="findings", findings=[dict(
                    id="chart", requirement="chart docs", owner="chart", evidence="docs in first commit",
                    required_outcome="ship together", decisive_verification="inspect chart diff", blocking=True)])

            f.native.steps.extend([
                lambda s: assigned(s, {"chart.md": 1}, changes={"chart.md": b"Chart guide\n"}),
                readiness, wrong_owner, lambda s: assigned(s, {"chart.md": 2}), readiness,
                lambda s: review(s, resolved_finding_ids=[item["id"] for item in s["open_findings"]])])
            code, result = f.command("run")
            self.assertEqual(code, 0, result)
            self.assertEqual(result["consumption"]["validation_runs"], 2)
            tip = result["accepted_fork"]
            self.assertNotEqual(tip, rejected[0]["commit"])
            self.assertEqual(repo.rev_parse(tip + "^{tree}"), rejected[0]["tree"])
            self.assertEqual(repo.text("diff", "--name-only", tip + "^", tip), "chart\nchart.md")

            # Reproduce the old accepted-pair bug independently of promotion.
            args = ["--target", f.target, "--yes", "--series", "single"]
            read_pair = DirectedStore.accepted

            def parent_instead_of_endpoint(store, project):
                return dict(read_pair(store, project), accepted_upstream=repo.rev_parse(tip + "^"))

            with patch.object(DirectedStore, "accepted", parent_instead_of_endpoint):
                code, result = command(f, "run", *args)
            self.assertEqual(code, 3, result)
            self.assertEqual(f.destination(), tip)
            f.native.steps.extend([implement, readiness, review])
            code, result = command(f, "run", *args)
            self.assertEqual(code, 0, result)
            self.assertEqual(repo.rev_parse(f.destination() + "^"), f.target)
            self.assertNotIn("series", result["final_candidate"])

    def test_single_reference_and_bad_selection(self):
        with DirectedFixture(conflict=False) as f:
            f.retain_settings()
            args = ["--target", f.endpoint, "--destination", "destination", "--yes", "--series"]
            for invalid in ("", "HEAD", f.f0 + "," + f.f0, f.u0):
                self.assertEqual(command(f, "run", *args, invalid)[0], 3)
                self.assertIsNone(f.batch())
            f.native.steps.extend([implement, readiness, review])
            code, result = command(f, "run", *args, f.f0)
            self.assertEqual(code, 0, result)
            self.assert_delivery(f, f.endpoint, [f.f0], result["accepted_fork"])

    def test_first_run_discovers_linear_fork_series_and_reuses_delivery(self):
        with DirectedFixture(conflict=False) as f:
            refs = [f.f0]
            for path in ("second.txt", "third.txt", "fourth.txt", "fifth.txt"):
                f.repository.write(path, (path + "\n").encode())
                refs.append(f.repository.commit("Add " + path))
            f.retain_settings()
            f.native.steps.extend([implement, readiness, review])
            code, result = command(f, "run", "--target", f.endpoint, "--destination", "destination", "--yes")
            self.assertEqual(code, 0, result)
            self.assertEqual(f.batch()["authority"]["config"]["reference_series"], refs)
            delivered = self.assert_delivery(f, f.endpoint, refs, result["accepted_fork"])
            self.assertEqual(f.repository.rev_parse("main"), refs[-1])
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            self.assertEqual(len(f.native.calls), 3)
            implementation, ready, final = f.batch()["details"]["turns"]
            for turn in (implementation, ready, final):
                self.assertIn("frozen project contract's delivery-history policy", Path(turn["prompt"]["path"]).read_text())
            self.assertIn("NOT hunk order", Path(implementation["prompt"]["path"]).read_text())
            self.assertIn("blocking findings at readiness even if the final tree is correct",
                          Path(ready["prompt"]["path"]).read_text())
            f.native.steps.extend([implement, readiness, review])
            code, result = command(f, "run", "--target", f.target, "--yes")
            self.assertEqual(code, 0, result)
            self.assertEqual(f.batch()["authority"]["config"]["reference_series"], delivered)
            self.assert_delivery(f, f.target, delivered, result["accepted_fork"])
            self.assertEqual((len(f.native.calls), result["consumption"]["validation_runs"]), (6, 1))

    def test_first_run_discovers_one_reference_or_explicit_single(self):
        for options in ([], ["--series", "single"]):
            with self.subTest(options=options), DirectedFixture(conflict=False) as f:
                f.retain_settings()
                f.native.steps.extend([implement, readiness, review])
                code, result = command(f, "run", "--target", f.endpoint, "--destination", "destination", "--yes", *options)
                self.assertEqual(code, 0, result)
                if options:
                    self.assertNotIn("series", result["final_candidate"])
                    self.assertNotIn("reference_series", f.batch()["authority"]["config"])
                else:
                    self.assert_delivery(f, f.endpoint, [f.f0], result["accepted_fork"])

    def test_first_run_nonlinear_history_requires_explicit_choice(self):
        with DirectedFixture(conflict=False) as f:
            repo = f.repository
            repo.git("checkout", "-b", "side", f.u0)
            repo.write("side.txt", b"side\n")
            side = repo.commit("Side responsibility")
            repo.git("checkout", "main")
            repo.git("merge", "--no-ff", "-m", "Merge side", side)
            fork = repo.rev_parse("HEAD")
            f.retain_settings()
            args = ["--target", f.endpoint, "--destination", "destination", "--yes"]
            code, result = command(f, "run", *args)
            self.assertEqual(code, 3, result)
            self.assertIn("DIRECTED_SERIES_INVALID", str(result))
            self.assertIn("--series single", str(result))
            self.assertIsNone(f.batch())
            self.assertFalse(f.native.calls)
            self.assertEqual(repo.rev_parse("HEAD"), fork)
            f.native.steps.extend([implement, readiness, review])
            code, result = command(f, "run", *args, "--series", "single")
            self.assertEqual(code, 0, result)
            self.assertNotIn("series", result["final_candidate"])

    @unittest.skipUnless(os.environ.get("FORKSYNC_SERIES_OBJECTS"), "optional local OpenCode Git objects")
    def test_wrong_opencode_owners_with_passing_reviewers(self):
        tls = "packages/cli/test/fixture/tls-ca-mode/harness.ts"
        paths = [*SCRIPTS, tls, PACKAGE, "packages/core/src/agent.ts", "packages/core/src/session/compaction-identity.ts",
                 "packages/ai/src/telemetry/splash.ts", "packages/cli/test/fixture/tls-ca-mode/direct-cli.ts"]

        def specimen(repo, **kwargs):
            opencode_objects(repo)
            base = CORRECTED + "~5"
            for path in repo.text("ls-tree", "-r", "--name-only", base, "--", *paths).splitlines():
                repo.write(path, repo.git("cat-file", "blob", base + ":" + path).stdout)
            upstream, _, endpoint, target = build_directed_repository(repo, **kwargs)
            for path in paths:
                repo.write(path, repo.git("cat-file", "blob", CORRECTED + ":" + path).stdout)
            return upstream, repo.commit("Combined fixture delta"), endpoint, target

        with patch("tests.support.directed_fixture.build_directed_repository", specimen), DirectedFixture(conflict=False) as f:
            repo = f.repository
            refs = repo.text("rev-list", "--reverse", "-5", CORRECTED).split()
            wrong = dict.fromkeys(SCRIPTS, 1) | {tls: 5, PACKAGE: [3, 4], "feature.txt": 1}
            f.retain_settings()
            f.native.steps.extend([lambda state: assigned(state, wrong), readiness, review])
            code, result = command(f, "run", "--target", f.endpoint, "--destination", "destination",
                                   "--series", ",".join(refs), "--yes")
            self.assertEqual(code, 0, result)
            commits = self.assert_delivery(f, f.endpoint, refs, result["accepted_fork"])
            self.assertEqual((len(f.native.calls), result["consumption"]["validation_runs"]), (3, 1))
            for slot, (actual, expected) in enumerate(zip(commits, refs, strict=True), 1):
                with self.subTest(slot=slot):
                    self.assertEqual(repo.text("diff", "--name-only", expected, actual, "--", *paths), "")

    @unittest.skipUnless(os.environ.get("FORKSYNC_SERIES_OBJECTS"), "optional local OpenCode Git objects")
    def test_corrected_and_misplaced_opencode_trees(self):
        with DirectedFixture(conflict=False) as f:
            repo = f.repository
            opencode_objects(repo)
            refs = repo.text("rev-list", "--reverse", "-5", CORRECTED).split()
            endpoint = repo.rev_parse(refs[0] + "^")
            paths = [repo.text("diff", "--no-renames", "--name-only", oid + "^", oid).splitlines() for oid in refs]
            counts = Counter(path for group in paths for path in group)
            self.assertEqual((len(counts), sum(n == 1 for n in counts.values())), (669, 640))
            self.assertEqual([i for i, group in enumerate(paths, 1) if PACKAGE in group], [3, 4])
            tree = repo.rev_parse(CORRECTED + "^{tree}")
            git = GitRepository.open(repo.path)
            config = dict(endpoint=endpoint, reference_series=refs)
            with RepositoryLock.acquire(repo.path) as lock:
                for tip in MISPLACED:
                    wrong = repo.text("rev-list", "--reverse", "-5", tip).split()
                    self.assertEqual(repo.rev_parse(wrong[0] + "^"), endpoint)
                    drift = [] if tip == MISPLACED[0] else [
                        "docs/fork/contract.md", "docs/fork/validation.md", "packages/ai-rs/AGENTS.md"]
                    for slot, (a, b) in enumerate(zip(refs, wrong, strict=True), 1):
                        self.assertEqual(repo.text("diff", "--name-only", a, b).splitlines(),
                                         sorted(drift + (SCRIPTS if slot == 1 else [])))
                    # Preserve the specimen's final content differences. Repair
                    # the three scripts and deliberately reversed package hunks.
                    owners = dict.fromkeys(SCRIPTS, 1) | {PACKAGE: [3, 4]} | dict.fromkeys(drift, 1)
                    candidate = reconstruct(git, lock, config, repo.rev_parse(tip + "^{tree}"), owners, 1700000000)
                    verify_delivery(git, config, candidate)
                    for oid, source, prior in zip(candidate["series"], refs, wrong, strict=True):
                        self.assertEqual(repo.text("diff", "--name-only", prior, oid).splitlines(),
                                         SCRIPTS if prior == wrong[0] else [])
                        self.assertEqual(repo.text("diff", "--name-only", source, oid).splitlines(), drift)
                        self.assertEqual(raw_identity(repo, oid), raw_identity(repo, source))
                for choice in (None, 3, [4, 3], [[3], [4]], "reference"):
                    owners = {} if choice is None else {PACKAGE: choice}
                    candidate = reconstruct(git, lock, config, tree, owners, 1700000000)
                    self.assertEqual([repo.rev_parse(c + "^{tree}") for c in candidate["series"]],
                                     [repo.rev_parse(c + "^{tree}") for c in refs])

    def opencode_references(self, repo):
        opencode_objects(repo)
        refs = repo.text("rev-list", "--reverse", "-5", "6bf8b54212e22a5f171e639f1db08a9dec768323").split()
        old = repo.text("rev-list", "--reverse", "-5", "5b621b4efd2b5cb66dea350cbf1d51b9ce8d4730").split()
        self.assertEqual([raw_identity(repo, oid)[1] for oid in refs], [raw_identity(repo, oid)[1] for oid in old])
        return refs, old

    @unittest.skipUnless(os.environ.get("FORKSYNC_SERIES_OBJECTS"), "optional local OpenCode Git objects")
    def test_opencode_objects(self):
        with DirectedFixture(conflict=False) as f:
            repo = f.repository
            refs, _ = self.opencode_references(repo)
            subjects = [
                "chore(validation): qualify native headless test infrastructure",
                "feat(opencode): enforce verified TLS CA policy across V2 runtimes",
                "feat(session): make long-running agent turns resilient to failures",
                "feat(opencode): add attempt-scoped generation telemetry",
                'Revert "feat(core): stop asking for external directory access by default (#53585)"',
            ]
            self.assertEqual([repo.text("show", "-s", "--format=%s", oid) for oid in refs], subjects)
            paths = ["script/test_n.py", "packages/cli/test/fixture/tls-ca-mode/harness.ts",
                     "packages/core/src/session/compaction-identity.ts", "packages/ai/src/telemetry/splash.ts",
                     "packages/core/src/agent.ts"]
            observer = "script/observations/native-admission/observe.py"
            for path in [*paths, observer]:
                repo.write(path, repo.git("cat-file", "blob", refs[-1] + ":" + path).stdout)
            initial = repo.commit("Combined fixture delta")
            f.retain_settings()
            # The endpoint lacks the revert file, but its entire mode and
            # blob match its sole owner. An unrelated slot cannot claim it.
            f.native.steps.extend([lambda state: assigned(state, {"feature.txt": 1, paths[-1]: 2}), readiness, review])
            code, result = command(f, "run", "--target", f.endpoint, "--destination", "destination",
                                   "--series", ",".join(refs), "--yes")
            self.assertEqual(code, 0, result)
            first = self.assert_delivery(f, f.endpoint, refs, result["accepted_fork"])
            for oid, path in zip(first, paths):
                self.assertIn(path, repo.text("diff", "--name-only", oid + "^", oid).splitlines())
            self.assertIn(observer, repo.text("diff", "--name-only", first[0], first[1]).splitlines())
            self.assertEqual(repo.rev_parse("main"), initial)
            self.assertEqual(repo.text("diff", "--name-only", first[-2], first[-1]), paths[-1])
            f.native.steps.extend([implement, readiness, review])
            code, result = command(f, "run", "--target", f.target, "--yes")
            self.assertEqual(code, 0, result)
            self.assert_delivery(f, f.target, first, result["accepted_fork"])

    @unittest.skipUnless(os.environ.get("FORKSYNC_SERIES_OBJECTS"), "optional local OpenCode Git objects")
    def test_historical_trees(self):
        with DirectedFixture(conflict=False) as f:
            repo = f.repository
            refs, old = self.opencode_references(repo)
            git = GitRepository.open(repo.path)
            with RepositoryLock.acquire(repo.path) as lock:
                for originals in (old, refs):
                    endpoint = repo.rev_parse(originals[0] + "^")
                    config = dict(endpoint=endpoint, reference_series=originals)
                    tree = repo.rev_parse(originals[-1] + "^{tree}")
                    candidate = reconstruct(git, lock, config, tree, {}, 1700000000)
                    verify_delivery(git, config, candidate)
                    for oid, source in zip(candidate["series"], originals, strict=True):
                        self.assertEqual(repo.rev_parse(oid + "^{tree}"), repo.rev_parse(source + "^{tree}"))
                        self.assertEqual(raw_identity(repo, oid), raw_identity(repo, source))
                # Earlier one-commit migration, before follow-up repairs. Exercise
                # ownership of transport changes absent from the later series.
                config = dict(endpoint=endpoint, reference_series=old)
                tree = repo.rev_parse("77c811bea6^{tree}")
                owners = {
                    "packages/ai/package.json": [[3, 4, 4, 3], 3],
                    "packages/ai/src/protocols/open-responses-channel.ts": 3,
                    "packages/ai/src/route.ts": 3,
                    "packages/ai/src/route/client.ts": 3,
                    "packages/ai/src/route/index.ts": 3,
                    "packages/ai/src/route/transport/index.ts": 3,
                    "packages/ai/src/route/transport/websocket-channel.ts": 3,
                    "packages/core/src/session/runner/step.ts": "reference",
                    "packages/core/test/aisdk.test.ts": "reference",
                    "packages/core/test/session-model-transport-live.test.ts": "reference",
                    "packages/core/test/session-runner.test.ts": "reference",
                }
                with self.assertRaisesRegex(ValueError, "assign paths"):
                    reconstruct(git, lock, config, tree, {}, 1700000000)
                candidate = reconstruct(git, lock, config, tree, owners, 1700000000)
                self.assertEqual(repo.rev_parse(candidate["commit"] + "^{tree}"), tree)
                self.assertEqual(repo.text("diff", "--name-only", candidate["parent"], candidate["commit"]),
                                 repo.text("diff", "--name-only", old[-2], old[-1]))

    def test_python_fork_real_checks_and_lost_cas_ack(self):
        import subprocess
        import sys
        from hashlib import sha256
        from zipfile import ZipFile

        def prices(repo, **kwargs):
            # Conventional Python library with the existing configured integration boundary.
            repo.write(".gitignore", b"__pycache__/\nnode_modules/.forksync-inputs/\n")
            repo.write("price.py", b"def price(n): return n\n")
            upstream = repo.commit("Initial library")
            repo.switch("upstream", create_from=upstream)
            repo.write("currency.py", b"unit = 'EUR'\n")
            endpoint = repo.commit("Select currency")
            repo.switch("main")
            repo.write("price.py", b"def price(n): return n * 2\n")
            repo.write("test_price.py", b"from price import price\nassert price(4) == 8\nassert price(0) == 0\nprint('prices checked')\n")
            repo.commit("Double unit prices")
            for path in (".specify/memory/constitution.md", "rules", "notes", "owners", "checks"):
                repo.write(path, b"Preserve doubled prices including zero. Run test_price.py.\n")
            repo.write("ci.py", Path(__file__).with_name("price_recipe.py").read_bytes())
            fork = repo.commit("Qualify prices\n\nCheck zero too.\n\nReviewed-by: Maintainer <a@example.org>")
            return upstream, fork, endpoint, endpoint

        with patch("tests.support.directed_fixture.build_directed_repository", prices), DirectedFixture() as f:
            repo = f.repository
            refs = [repo.rev_parse("HEAD^"), f.f0]
            f.config.update(reference_series=refs, knowledge=dict(contract="rules", keepers="notes", seams="owners"))
            env = dict(REPORT_DIR=str(f.root))
            receipt = Path(subprocess.check_output([sys.executable, "ci.py"], cwd=repo.path,
                                                    env=dict(os.environ, **env), text=True).strip())
            reference = dict(id="prices", path=str(receipt), sha256=sha256(receipt.read_bytes()).hexdigest(),
                             candidate_commit=f.f0, candidate_tree=repo.rev_parse("HEAD^{tree}"))
            f.config["validation"].update(authority="checks", recipe="ci.py", environment=env,
                                          policy=dict(reference_receipts=[reference]))
            f.write_config()
            code, result = f.command("init")
            self.assertEqual(code, 1, result)
            f.native.steps.extend([implement, readiness, review])
            original = GitRepository.update_ref_cas

            def lose_ack(git, lock, ref, new, old, **kwargs):
                outcome = original(git, lock, ref, new, old, **kwargs)
                if ref == "refs/heads/destination":
                    raise Hold("lost acknowledgement", code="LOST_ACK", stage="promotion")
                return outcome

            with patch.object(GitRepository, "update_ref_cas", lose_ack):
                code, result = f.command("run")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "LOST_ACK")
            tip = f.destination()
            self.assertNotEqual(tip, f.f0)
            with patch.object(GitRepository, "update_ref_cas", side_effect=AssertionError("duplicate CAS")):
                code, result = f.command("resume")
            self.assertEqual(code, 0, result)
            self.assertEqual((result["accepted_upstream"], result["accepted_fork"]), (f.endpoint, tip))
            self.assert_delivery(f, f.endpoint, refs, tip)
            archive = f.batch()["details"]["last_validation"]["archive"]
            with ZipFile(archive["path"]) as evidence:
                self.assertIn(b"prices checked", evidence.read("prices.log"))

    def test_bad_chain_tree_and_raw_message_never_reach_review(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            repo = f.repository
            repo.write("manual", b"v2\n")
            second = repo.commit("Document feature")
            f.config.update(accepted_fork=second, reference_series=[f.f0, second])
            f.frozen_references()
            f.write_config()
            self.assertEqual(f.command("init")[0], 1)
            anchor = repo.rev_parse("HEAD")
            original = GitRepository.write_object

            def damage(git, lock, kind, data):
                if kind == "commit":
                    data = alter(data)
                return original(git, lock, kind, data)

            bad_base = lambda raw: raw.replace(f.endpoint.encode(), f.u0.encode())
            changes = [
                (bad_base, "DIRECTED_SERIES_INVALID"),
                # Replace only the first tree. The last commit still names the checkpoint tree.
                (lambda raw: raw.replace(raw.splitlines()[0], b"tree " + repo.rev_parse(f.endpoint + "^{tree}").encode())
                 if f.endpoint.encode() in raw else raw, "DIRECTED_COMMIT_MISMATCH"),
                (lambda raw: raw.rstrip(b"\n"), "DIRECTED_SERIES_INVALID"),
                (lambda raw: raw.replace(b"+0000\ncommitter", b"-0300\ncommitter"), "DIRECTED_SERIES_INVALID"),
                (lambda raw: raw.replace(repo.rev_parse(anchor + "^{tree}").encode(),
                                         repo.rev_parse(second + "^{tree}").encode()), "DIRECTED_COMMIT_MISMATCH"),
            ]
            for alter, expected in changes:
                with patch.object(GitRepository, "write_object", damage):
                    code, result = f.command("resume")
                self.assertEqual(code, 3, result)
                self.assertEqual(result["blocker"]["code"], expected)
                self.assertEqual(repo.rev_parse("HEAD"), anchor)
                self.assertEqual(f.destination(), second)
                self.assertEqual(result["consumption"]["validation_runs"], 0)
                self.assertFalse(f.native.calls)
            f.native.steps.extend([readiness, lambda s: review(s, review_ref="R000000000000")])
            code, result = f.command("resume")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_REVIEW_STALE")
            self.assertEqual(f.destination(), second)
            f.native.steps.append(review)
            code, result = f.command("resume")
            self.assertEqual(code, 0, result)
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            self.assertEqual(repo.rev_parse(f.destination() + "^^"), f.endpoint)

    def test_unassigned_change_holds_then_recovers_after_adoption(self):
        with DirectedFixture(conflict=False) as f:
            repo = f.repository
            repo.write("chart", b"v1\n")
            second = repo.commit("Add chart")
            f.config.update(accepted_fork=second, reference_series=[f.f0, second])
            f.frozen_references()
            f.write_config()
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.extend([lambda s: implement(s, changes={"chart.md": b"Guide\n"}), implement])
            code, result = f.command("run")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_NO_PROGRESS")
            self.assertIn("chart.md", result["series_issue"]["reason"])
            self.assertIsNone(result["final_candidate"])
            self.assertEqual(f.destination(), second)
            f.native.steps.extend([lambda s: assigned(s, {"chart.md": 2}), readiness, review])
            original = GitRepository.adopt_candidate_commit

            def stop_after_adoption(*args):
                original(*args)
                raise Hold("stop after work CAS", code="SIMULATED_STOP", stage="shape")

            with patch.object(GitRepository, "adopt_candidate_commit", stop_after_adoption):
                code, result = f.command("resume")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "SIMULATED_STOP")
            self.assertEqual(result["pending_effect"]["kind"], "shape")
            self.assertEqual(result["consumption"]["validation_runs"], 0)
            self.assertEqual(f.destination(), second)
            intended = repo.rev_parse("HEAD")
            with patch.object(GitRepository, "write_object", side_effect=AssertionError("reconstructed twice")):
                code, result = f.command("resume")
            self.assertEqual(code, 0, result)
            self.assert_delivery(f, f.endpoint, [f.f0, second], intended)
