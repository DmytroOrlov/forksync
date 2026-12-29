"""Project-owned source, protected invocations and independent coverage review."""

import json
from pathlib import Path
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from forksync.directed import controller
from forksync.directed.state import digest, identity, read_evidence
from tests.directed.test_findings_loop import FINDING
from tests.support.directed_fixture import DirectedFixture, implement, readiness, review


class RecipeEvolutionTests(unittest.TestCase):
    def test_rejected_omission_then_exact_repaired_invocation(self):
        with DirectedFixture(conflict=False) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            original = fixture.batch()["authority"]["recipe"]
            working = fixture.repository.path / "validation.py"
            source = working.read_bytes()
            omitted = source.replace(b'profile["identities"]', b'profile["identities"][:1]')
            repaired = source + b"\n# updated native setup\n"
            states = []

            def omit(state):
                states.append(state)
                return implement(state, changes={"validation.py": omitted})

            def reject(state):
                states.append(state)
                return review(state, verdict="findings", findings=[dict(
                    FINDING, owner="validation.py", requirement="Exercise all three fixture cases",
                    evidence="Native log contains only the first case.")])

            def repair(state):
                states.append(state)
                self.assertEqual(fixture.destination(), fixture.f0)
                return implement(state, changes={"validation.py": repaired})

            def accept(state):
                states.append(state)
                return review(state, resolved_finding_ids=[state["open_findings"][0]["id"]])

            fixture.native.steps.extend([omit, readiness, reject, repair, readiness, accept])
            code, result = fixture.command("run")
            self.assertEqual(code, 0, result)
            details = fixture.batch()["details"]
            self.assertEqual(details["consumption"]["validation_runs"], 2)
            self.assertEqual(fixture.destination(), states[-1]["final_candidate"]["commit"])
            self.assertEqual(states[2]["latest_validation"], states[1]["latest_validation"])
            for state in states:
                self.assertEqual(state["original_recipe"]["sha256"], digest(source))
                self.assertEqual(Path(state["original_recipe"]["path"]).read_bytes(), source)
                invocation = state["validation_recipe"]
                self.assertEqual(invocation["argv_prefix"][:-1], original["argv"][:-1])
                if state["role"] == "implement":
                    self.assertEqual(invocation["argv_prefix"][-1], str(working))
                    self.assertNotIn("sha256", invocation)
            _, first, rejected, _, second, accepted = details["turns"]
            for state, prior, final, expected in (
                (states[1], first, rejected, omitted),
                (states[3], second, accepted, repaired),
            ):
                manifest = final["manifest"]
                self.assertEqual(prior["manifest"]["candidate_recipe"], manifest["candidate_recipe"])
                self.assertIsNone(prior["manifest"]["validation"])
                recipe = json.loads(read_evidence(manifest["candidate_recipe"]))
                receipt = json.loads(read_evidence(manifest["validation"]))
                self.assertEqual(recipe["baseline"], state["final_candidate"]["commit"])
                self.assertEqual(recipe["sha256"], digest(expected))
                self.assertEqual(Path(recipe["argv"][-1]).read_bytes(), expected)
                self.assertEqual(recipe["argv"], state["validation_recipe"]["argv_prefix"])
                self.assertEqual(receipt["argv"], recipe["argv"])
                self.assertEqual(receipt["recipe_metadata_sha256"], identity(recipe))
                self.assertEqual(receipt["recipe_sha256"], digest(expected))
                self.assertEqual(state["latest_validation"]["recipe_sha256"], digest(expected))
                with ZipFile(receipt["archive"]["path"]) as archive:
                    self.assertEqual(json.loads(archive.read("receipt.json"))["recipe_sha256"], digest(expected))
                    self.assertEqual(b"(pass) third" in archive.read("logs/unit.log"), expected == repaired)

    def test_historical_external_recipe_does_not_authorize_red(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            external = Path(__file__).parents[1] / "support/directed_recipe.py"
            suffix = b"\n# historical external invocation\n"
            evolved = external.read_bytes() + suffix
            fixture.frozen_references(recipe_suffix=suffix)
            fixture.write_config()
            code, result = fixture.command("init")
            self.assertEqual(code, 1, result)
            fixture.write_profile(failures=[{"file": "unit.test.ts", "name": "first"}])

            def assess(state):
                for reference in state["reference_evidence"].values():
                    self.assertEqual(reference["recipe_sha256"], digest(evolved))
                return review(state, validation_assessment="Different bytes alone are insufficient.")

            fixture.native.steps.extend([readiness, assess])
            code, result = fixture.command("run")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_VALIDATION_REFERENCE_MISSING")
            self.assertEqual(fixture.destination(), fixture.f0)

    def test_shape_recovery_never_rebuilds_recorded_inputs(self):
        with DirectedFixture(conflict=False) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            path = fixture.repository.path / "validation.py"
            evolved = path.read_bytes() + b"\n# repaired after continuation\n"

            def partial(state):
                result, changes = implement(state, status="continue", changes={"validation.py": b"unfinished ("})
                result["remaining_obligations"] = ["Restore the working validation recipe and verify its syntax."]
                return result, changes

            def restore(state):
                self.assertEqual(state["validation_recipe"]["path"], str(path))
                self.assertEqual(path.read_bytes(), b"unfinished (")
                return implement(state, changes={"validation.py": evolved})

            fixture.native.steps.extend([partial, restore, readiness, review])
            complete = controller.Controller.complete
            shaped = {}

            def crash(current, effect, *args, **kwargs):
                if effect["kind"] == "shape":
                    shaped.update(effect["intent"])
                    raise RuntimeError("interrupted after adoption")
                return complete(current, effect, *args, **kwargs)

            with patch.object(controller.Controller, "complete", crash):
                self.assertEqual(fixture.command("run")[0], 6)
            metadata = shaped["candidate_recipe"]
            data = read_evidence(metadata)
            copy = Path(json.loads(data)["argv"][-1])
            self.assertEqual(copy.read_bytes(), evolved)
            for target, replacement in ((copy, None), (copy, b"pass"), (Path(metadata["path"]), b"{}")):
                with self.subTest(target=target, replacement=replacement):
                    original = target.read_bytes()
                    if replacement is None:
                        target.unlink()
                    else:
                        target.write_bytes(replacement)
                    code, result = fixture.command("resume")
                    self.assertEqual(code, 3, result)
                    self.assertEqual(result["pending_effect"]["kind"], "shape")
                    self.assertEqual(result["consumption"]["validation_runs"], 0)
                    self.assertEqual(fixture.destination(), fixture.f0)
                    self.assertEqual(target.read_bytes() if target.exists() else None, replacement)
                    target.write_bytes(original)
            code, result = fixture.command("resume")
            self.assertEqual(code, 0, result)
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            self.assertEqual(fixture.destination(), shaped["new"]["commit"])
            self.assertEqual(fixture.batch()["details"]["candidate_recipe"], metadata)

    def test_no_fallback_for_unusable_final_source(self):
        for kind in ("missing", "invalid", "symlink"):
            with self.subTest(kind=kind), DirectedFixture(conflict=False) as fixture:
                self.assertEqual(fixture.command("init")[0], 1)

                def break_recipe(state):
                    path = fixture.repository.path / "validation.py"
                    path.unlink()
                    if kind == "invalid":
                        path.write_text("unfinished (")
                    elif kind == "symlink":
                        path.symlink_to("feature.txt")
                    return implement(state)

                fixture.native.steps.append(break_recipe)
                code, result = fixture.command("run")
                self.assertEqual(code, 3, result)
                self.assertEqual(result["consumption"]["validation_runs"], 0)
                self.assertEqual(fixture.destination(), fixture.f0)

    def test_tamper_after_execution_preserves_receipt_without_replay(self):
        with DirectedFixture(conflict=False) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            source = (fixture.repository.path / "validation.py").read_bytes()
            changed = source.replace(b"sys.exit(main())", b'code = main()\n    Path(__file__).write_text("pass")\n    sys.exit(code)')
            fixture.native.steps.extend([lambda state: implement(state, changes={"validation.py": changed}), readiness])
            for command in ("run", "resume"):
                code, result = fixture.command(command)
                self.assertEqual(code, 3, result)
                receipt = result["last_validation"]
                self.assertEqual(receipt["recipe_sha256"], digest(changed))
                self.assertEqual(receipt["exit_code"], 0)
                self.assertTrue(receipt["writers_reconciled"])
                self.assertTrue(read_evidence(receipt["archive"]))
                self.assertEqual(result["pending_effect"]["kind"], "validation")
                self.assertEqual(result["consumption"]["validation_runs"], 1)
                self.assertEqual(fixture.destination(), fixture.f0)

    def test_changed_validation_intent_cannot_launch_another_command(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.append(readiness)
            begin = controller.DirectedStore.begin
            marker = fixture.root / "wrong-command"

            def corrupt(store, batch, kind, intent):
                if kind == "validation":
                    intent["argv"] = ["/usr/bin/touch", str(marker)]
                    intent["argv_sha256"] = identity(intent["argv"])
                return begin(store, batch, kind, intent)

            with patch.object(controller.DirectedStore, "begin", corrupt):
                code, result = fixture.command("run")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_VALIDATION_STALE")
            self.assertFalse(marker.exists())
            self.assertEqual(fixture.destination(), fixture.f0)

    def test_accept_cannot_replace_the_validated_copy(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)

            def replace(state):
                Path(state["validation_recipe"]["path"]).write_text("pass")
                return review(state)

            fixture.native.steps.extend([readiness, replace])
            code, result = fixture.command("run")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_INPUT_CHANGED")
            self.assertEqual(fixture.destination(), fixture.f0)

    def test_markerless_authority_keeps_the_protected_project_path(self):
        from forksync.directed.state import canonical

        freeze = controller.freeze

        def old_authority(config, repository, directory):
            authority = freeze(config, repository, directory)
            del authority["recipe_evolution"]
            for reference in authority["references"].values():
                del reference["recipe_sha256"]
            (directory / "authority.json").write_text(canonical(authority))
            return authority

        with DirectedFixture(conflict=False) as fixture:
            with patch.object(controller, "freeze", old_authority):
                self.assertEqual(fixture.command("init")[0], 1)

            def edit(state):
                self.assertIn("validation.py", state["boundaries"]["protected_paths"])
                self.assertEqual(state["validation_recipe"]["path"], fixture.batch()["authority"]["recipe"]["argv"][-1])
                return implement(state, changes={"validation.py": b"pass"})

            fixture.native.steps.append(edit)
            code, result = fixture.command("resume")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_PROTECTED_PATH")
            self.assertEqual(fixture.destination(), fixture.f0)

    def test_reference_requires_digest_and_well_formed_recorded_identity(self):
        with DirectedFixture() as fixture:
            reference = fixture.config["validation"]["policy"]["reference_receipts"][0]
            archive = Path(reference["path"])
            with ZipFile(archive) as original:
                members = {name: original.read(name) for name in original.namelist()}
            for value in (None, "z" * 64, "a" * 63, "stale-digest"):
                with self.subTest(value=value):
                    receipt = json.loads(members["receipt.json"])
                    if value is None:
                        del receipt["recipe_sha256"]
                    elif value != "stale-digest":
                        receipt["recipe_sha256"] = value
                    with ZipFile(archive, "w") as amended:
                        for name, data in members.items():
                            amended.writestr(name, json.dumps(receipt) if name == "receipt.json" else data)
                    reference["sha256"] = "0" * 64 if value == "stale-digest" else digest(archive.read_bytes())
                    fixture.write_config()
                    code, result = fixture.command("init")
                    if value == "stale-digest":
                        self.assertEqual(code, 5, result)
                        self.assertEqual(result["diagnostics"][0]["code"], "DIRECTED_EVIDENCE_CHANGED")
                    else:
                        self.assertEqual(code, 3, result)
                        self.assertEqual(result["blocker"]["code"], "DIRECTED_FREEZE_FAILED")
                    self.assertIsNone(fixture.batch())

    def test_self_consistent_metadata_from_wrong_source_cannot_launch(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            step = controller.git_step

            def substitute(current, operation):
                step(current, operation)
                if operation == "shape":
                    # F0 has identical script bytes but a different baseline and invocation.
                    current.details["candidate_recipe"] = current.store.receipt(
                        current.batch["batch_id"], current.json_bytes(current.authority["recipe"]))
                    current.store.save(current.batch)

            with patch.object(controller, "git_step", substitute):
                code, result = fixture.command("run")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_INPUT_CHANGED")
            self.assertEqual(result["consumption"]["validation_runs"], 0)
            self.assertEqual(fixture.destination(), fixture.f0)

    def test_resumed_cas_rechecks_actual_prepared_candidate_bytes(self):
        from forksync.git_engine import GitRepository

        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.extend([readiness, review])
            update = GitRepository.update_ref_cas

            def stop(repository, lock, ref, *args, **kwargs):
                if ref == "refs/heads/destination":
                    raise RuntimeError("interrupted before promotion")
                return update(repository, lock, ref, *args, **kwargs)

            with patch.object(GitRepository, "update_ref_cas", stop):
                self.assertEqual(fixture.command("run")[0], 6)
            receipt = fixture.batch()["details"]["last_validation"]
            Path(receipt["argv"][-1]).write_text("pass")
            code, result = fixture.command("resume")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["pending_effect"]["kind"], "promotion")
            self.assertEqual(result["blocker"]["code"], "DIRECTED_INPUT_CHANGED")
            self.assertEqual(result["last_validation"], receipt)
            self.assertEqual(fixture.destination(), fixture.f0)
