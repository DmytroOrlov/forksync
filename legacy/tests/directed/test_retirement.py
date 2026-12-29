"""Public retirement against disposable Git, journal and owned process state."""

from contextlib import closing
import json
from pathlib import Path
import sqlite3
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from forksync.directed import native
from forksync.directed.config import INSTRUCTIONS, LEGACY_INSTRUCTIONS
from forksync.directed.state import DirectedStore, identity, state_directory
from forksync.git_engine import GitRepository
from tests.directed.test_findings_loop import FINDING
from tests.support.directed_fixture import DirectedFixture, readiness, review


observations = []


def tearDownModule():
    for observation in observations:
        print(json.dumps(observation))


def database(fixture):
    layout = GitRepository.open(fixture.repository.path).layout
    return closing(sqlite3.connect(state_directory(layout) / "state.db"))


def retire(fixture, batch, reason="Replace experiment"):
    return fixture.command("retire", "--run-id", batch["batch_id"], "--reason", reason)


def snapshot(fixture):
    with database(fixture) as db:
        rows = {table: db.execute(f"SELECT rowid,* FROM {table} ORDER BY rowid").fetchall()
                for table in ("batches", "effects", "accepted_state")}
    repo = fixture.repository
    result = dict(rows, refs=repo.text("show-ref"), branch=repo.text("branch", "--show-current"),
                  head=repo.rev_parse("HEAD"), dirty=repo.text("status", "--porcelain"))
    observations.append(dict(result, batches=[(r[0], r[1], r[3], r[5], r[6], identity(r[7])) for r in rows["batches"]],
                          effects=[(r[1], r[3], r[4], identity(r)) for r in rows["effects"]]))
    return result


def legacy_journal(fixture):
    with database(fixture) as db:
        db.executescript("""
            CREATE TABLE legacy (
                batch_id TEXT PRIMARY KEY, project_id TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('active','hold','accepted')),
                authority_json TEXT NOT NULL, authority_sha256 TEXT NOT NULL,
                next_operation TEXT NOT NULL, details_json TEXT NOT NULL
            );
            INSERT INTO legacy SELECT * FROM batches;
            DROP TABLE batches;
            ALTER TABLE legacy RENAME TO batches;
            CREATE UNIQUE INDEX unresolved_batch ON batches ((1))
                WHERE status != 'accepted' OR next_operation != 'done';
            UPDATE batches SET rowid=81;
            INSERT INTO batches SELECT  'z-earlier', project_id, 'accepted', authority_json || ' ',
                authority_sha256, 'done', details_json || ' ' FROM batches;
            UPDATE batches SET rowid=7 WHERE batch_id='z-earlier';
        """)
        accepted = dict(accepted_upstream=fixture.u0, accepted_fork=fixture.f0, receipt="previous")
        db.execute("INSERT INTO accepted_state VALUES ('fixture',?)", (json.dumps(accepted, indent=2),))
        db.commit()


class DirectedRetirementTests(unittest.TestCase):
    def test_retire_preserves_unaccepted_history_and_allows_next_init(self):
        with DirectedFixture() as f:
            f.config["limits"]["max_model_turns"] = 1
            f.config["instructions"] = {role: {"sha256": digest} for role, (_, digest) in LEGACY_INSTRUCTIONS.items()}
            f.write_config()
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.append(lambda state: "plan only")
            self.assertEqual(f.command("run")[0], 3)
            batch = f.batch()
            before = snapshot(f)
            self.assertFalse(before["accepted_state"])
            self.assertEqual(batch["details"]["consumption"]["turns"], 1)
            f.config_path.unlink()
            code, result = retire(f, batch)
            self.assertEqual(code, 0, result)
            self.assertEqual((result["status"], result["operation"]), ("retired", "done"))
            self.assertEqual(result["retirement_reason"], "Replace experiment")
            self.assertEqual(f.command("resume", "--engineering-context", str(f.profile))[0], 3)
            self.assertIn("init", result["next_action"])
            after = snapshot(f)
            self.assertEqual(after["accepted_state"], [])
            self.assertEqual(after["refs"], before["refs"])
            self.assertEqual((after["branch"], after["head"], after["dirty"]), ("destination", f.f0, ""))
            self.assertEqual(after["effects"][:-1], before["effects"])
            effect = after["effects"][-1]
            self.assertEqual(effect[3:5], ("retire", "completed"))
            intent = json.loads(effect[5])
            self.assertIsNone(intent["accepted"])
            self.assertEqual(intent["prior_blocker"], batch["details"]["blocker"])
            self.assertEqual(f.batch()["authority"], batch["authority"])
            for key, value in batch["details"].items():
                if key != "blocker":
                    self.assertEqual(f.batch()["details"][key], value)
            self.assertEqual(len(f.native.calls), 1)
            self.assertIsNotNone(next(iter(f.native_processes.values())).poll())
            del f.config["instructions"]
            f.write_config(omit_pair=True)
            code, result = f.command("init")
            self.assertEqual(code, 1, result)
            self.assertNotEqual(result["batch_id"], batch["batch_id"])
            self.assertEqual((result["accepted_upstream"], result["accepted_fork"]), (f.u0, f.f0))
            self.assertEqual({k: v["sha256"] for k, v in f.batch()["authority"]["instructions"].items()},
                             {k: v[1] for k, v in INSTRUCTIONS.items()})

    def test_legacy_journal_migrates_without_reordering_or_losing_rows(self):
        with DirectedFixture() as f:
            self.assertEqual(f.command("init")[0], 1)
            batch = f.batch()
            legacy_journal(f)
            before = snapshot(f)
            self.assertEqual(f.command("status")[1]["batch_id"], batch["batch_id"])
            with database(f) as db:
                self.assertNotIn("retired", db.execute("SELECT sql FROM sqlite_master WHERE name='batches'").fetchone()[0])
            code, result = retire(f, batch)
            self.assertEqual(code, 0, result)
            after = snapshot(f)
            self.assertEqual(after["batches"][0], before["batches"][0])
            self.assertEqual([r[0] for r in after["batches"]], [7, 81])
            self.assertEqual(after["batches"][1][4:6], before["batches"][1][4:6])
            self.assertEqual(after["effects"][:-1], before["effects"])
            self.assertEqual(after["accepted_state"], before["accepted_state"])
            self.assertEqual(json.loads(after["effects"][-1][5])["accepted"], json.loads(before["accepted_state"][0][2]))
            self.assertEqual(after["refs"], before["refs"])
            with database(f) as db:
                self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
            f.write_config(omit_pair=True)
            self.assertEqual(f.command("init")[0], 1)

    def test_retirement_retries_preserve_one_intent_and_exhausted_review_history(self):
        real_stop = native.stop_client
        with DirectedFixture(conflict=False, skip=True, observe_database=True) as f:
            f.config["limits"].update(max_model_turns=2, max_validation_runs=1)
            f.write_config()
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.extend([readiness, lambda state: review(state, verdict="findings", findings=[FINDING])])
            code, held = f.command("run")
            self.assertEqual(code, 3, held)
            self.assertEqual(held["open_findings"], 1)
            self.assertEqual(held["consumption"]["validation_runs"], 1)
            batch = f.batch()
            details = batch["details"]
            runtime = details["runtime"]
            # The first generation already closed for validation. Retirement
            # must address the generation which ran the independent review.
            root = Path(runtime["launch_directory"])
            self.assertTrue(native.runtime_stopped(details["runtime_history"][0], details["session_history"]))
            process = f.native_processes[runtime["pid"]]
            before = snapshot(f)
            f.native.active = {"other": {"type": "busy"}}
            self.assertEqual(retire(f, batch)[0], 3)
            self.assertFalse((root / "stop.json").exists())
            pending = snapshot(f)["effects"][-1]
            self.assertEqual(pending[3:5], ("retire", "pending"))
            f.native.active = {}
            # Preserve the new observation without changing the prior history
            # or treating the peer as a batch session on retirement retries.
            activity = f.batch()["details"]["admission_activity"]
            self.assertEqual(set(activity), {"other"})
            self.assertEqual(activity["other"]["effect_id"], pending[1])
            self.assertEqual(activity["other"]["operation"], batch["next_operation"])
            with patch.object(f.native, "running_jobs", lambda sid, **kw: [{}] if sid == "other" else []):
                self.assertEqual(retire(f, batch)[0], 3)
                self.assertFalse((root / "stop.json").exists())
                self.assertEqual(snapshot(f)["effects"][-1], pending)
            self.assertEqual(f.command("init")[0], 3)
            self.assertEqual(retire(f, batch, "different")[0], 3)
            with patch("forksync.directed.controller.DirectedConfig.load") as load:
                for name in ("resume", "run"):
                    code, refused = f.command(name)
                    self.assertEqual(code, 3, refused)
                    self.assertIn("retire", refused["next_action"])
                load.assert_not_called()
            self.assertIsNone(process.poll())
            with patch.object(f, "stop_process", side_effect=RuntimeError("after request")):
                self.assertEqual(retire(f, batch)[0], 6)
            self.assertTrue((root / "stop.json").exists())
            f.stop_process(process)
            # The actual stop path cannot infer closure from a missing PID.
            # Expire the real stop wait immediately (it adds five seconds of grace).
            with (patch.object(native, "stop_client", real_stop),
                  patch.object(native, "reattach") as attach,
                  patch.object(native, "limits", return_value=SimpleNamespace(shutdown_seconds=-5))):
                code, refused = retire(f, batch)
                self.assertEqual(code, 3, refused)
                self.assertEqual(refused["blocker"]["code"], "DIRECTED_RUNTIME_SHUTDOWN_UNKNOWN")
                attach.assert_not_called()
            self.assertEqual(snapshot(f)["effects"][-1], pending)
            f.stop_client(runtime, None, details["session_history"])
            with patch.object(native, "stop_client", real_stop), patch.object(native, "reattach") as attach:
                with (Path(runtime["database"]).open("rb"),
                      patch.object(DirectedStore, "complete", side_effect=RuntimeError("before commit"))):
                    self.assertEqual(retire(f, batch)[0], 6)
                switched = snapshot(f)
                self.assertEqual(switched["branch"], "destination")
                self.assertEqual(switched["effects"][-1], pending)
                self.assertEqual(f.command("init")[0], 3)
                with Path(runtime["database"] + "-wal").open("wb"):
                    code, done = retire(f, batch)
                self.assertEqual(code, 0, done)
                attach.assert_not_called()
            after = snapshot(f)
            self.assertEqual(after["refs"], before["refs"])
            self.assertEqual(after["effects"][-1][1], pending[1])
            self.assertEqual(after["effects"][:-1], before["effects"])
            self.assertEqual(len(f.native.calls), 2)
            self.assertEqual(len(f.native_processes), 2)
            self.assertTrue(all(child.poll() == 0 for child in f.native_processes.values()))
            self.assertEqual(f.batch()["details"], dict({k: v for k, v in details.items() if k != "blocker"},
                                                       admission_activity=activity, retirement_reason="Replace experiment"))

    def test_terminal_replay_and_pair_binding_before_successor(self):
        with DirectedFixture() as f:
            self.assertEqual(f.command("init")[0], 1)
            batch = f.batch()
            self.assertEqual(retire(f, batch, "  ")[0], 3)
            self.assertEqual(retire(f, batch)[0], 0)
            terminal = snapshot(f)
            with patch.object(native, "verify_profile") as profile:
                self.assertEqual(retire(f, batch)[0], 0)
                self.assertEqual(retire(f, batch, "other")[0], 3)
                self.assertEqual(f.command("status")[1]["status"], "retired")
                f.config_path.unlink()
                for name in ("run", "resume"):
                    code, response = f.command(name)
                    self.assertEqual(code, 3, response)
                    self.assertIn("init", response["next_action"])
                profile.assert_not_called()
            for key in ("accepted_fork", "accepted_upstream"):
                f.write_config(omit_pair=True)
                f.config_path.write_text(json.dumps(json.loads(f.config_path.read_text()) | {key: f.endpoint}))
                code, response = f.command("init")
                self.assertEqual(code, 3, response)
                self.assertIn("explicit accepted pair", response["detail"])
                self.assertEqual(snapshot(f), terminal)
            f.write_config(omit_pair=True)
            self.assertEqual(f.command("init")[0], 1)
            successor = snapshot(f)
            with patch.object(native, "verify_profile") as profile:
                self.assertEqual(retire(f, batch)[0], 3)
                profile.assert_not_called()
            self.assertEqual(snapshot(f), successor)
            native.start_client.assert_not_called()
            native.stop_client.assert_not_called()

    def test_legacy_failure_after_drop_restores_schema_rows_and_foreign_keys(self):
        with DirectedFixture() as f:
            self.assertEqual(f.command("init")[0], 1)
            batch = f.batch()
            legacy_journal(f)
            before = snapshot(f)
            enforcement = []

            class FailRename(sqlite3.Connection):
                def execute(self, sql, *args):
                    if sql.startswith("ALTER TABLE"):
                        old_table = super().execute("SELECT sql FROM sqlite_master WHERE name='batches'").fetchone()
                        if old_table is None:
                            raise sqlite3.OperationalError("interrupted rebuild")
                    return super().execute(sql, *args)

                def close(self):
                    enforcement.append(self.execute("PRAGMA foreign_keys").fetchone()[0])
                    super().close()

            connect = sqlite3.connect
            with patch.object(sqlite3, "connect", side_effect=lambda *a, **kw: connect(*a, **kw, factory=FailRename)):
                self.assertEqual(retire(f, batch)[0], 2)
            self.assertEqual(enforcement, [1])
            self.assertEqual(snapshot(f), before)
            with database(f) as db:
                schema = db.execute("SELECT sql FROM sqlite_master WHERE name IN ('batches','unresolved_batch')").fetchall()
                self.assertEqual(len(schema), 2)
                self.assertNotIn("retired", str(schema))
                self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_missing_checkpoint_probe_and_other_pending_effects_never_start_cleanup(self):
        with DirectedFixture() as f:
            self.assertEqual(f.command("init")[0], 1)
            batch = f.batch()
            with database(f) as db:
                for kind in ("prompt", "validation", "activate", "promotion"):
                    db.execute("INSERT INTO effects VALUES (?, ?, ?, 'pending', '{}', NULL, 1, NULL)",
                               (kind, batch["batch_id"], kind))
                    db.commit()
                    before = snapshot(f)
                    code, refused = retire(f, batch)
                    self.assertEqual(code, 3, refused)
                    self.assertEqual(refused["blocker"]["code"], "DIRECTED_PENDING_EFFECT")
                    self.assertEqual(snapshot(f), before)
                    db.execute("DELETE FROM effects WHERE status='pending'")
                original = db.execute("SELECT details_json FROM batches").fetchone()[0]
                details = json.loads(original)
                del details["current_checkpoint"]
                db.execute("UPDATE batches SET details_json=?", (json.dumps(details),))
                db.commit()
                self.assertIn("checkpoint", retire(f, batch)[1]["detail"])
                db.execute("UPDATE batches SET details_json=?", (original,))
                db.commit()
            marker = state_directory(GitRepository.open(f.repository.path).layout) / "probes/attempts/unresolved"
            marker.mkdir(parents=True)
            (marker / "profile-start.json").write_text("{}")
            before = snapshot(f)
            self.assertEqual(retire(f, batch)[1]["blocker"]["code"], "DIRECTED_PROBE_WRITER_UNKNOWN")
            self.assertEqual(snapshot(f), before)
            native.stop_client.assert_not_called()

    def test_recovery_rejects_changed_workspace_refs_and_accepted_metadata(self):
        with DirectedFixture(observe_database=True) as f:
            self.assertEqual(f.command("init")[0], 1)
            batch = f.batch()
            legacy_journal(f)
            repo = f.repository
            work = batch["details"]["work_branch"]
            with patch.object(DirectedStore, "require_accepted", side_effect=RuntimeError("interrupted")):
                self.assertEqual(retire(f, batch)[0], 6)
            frozen = snapshot(f)
            self.assertEqual(frozen["effects"][-1][3:5], ("retire", "pending"))

            def blocked():
                before = snapshot(f)
                self.assertEqual(retire(f, batch)[0], 3)
                self.assertEqual(snapshot(f), before)
                self.assertEqual(before["effects"], frozen["effects"])

            for path in ("feature.txt", "untracked"):
                file = repo.path / path
                original = file.read_bytes() if file.exists() else None
                file.write_bytes(b"operator")
                blocked()
                self.assertEqual(file.read_bytes(), b"operator")
                if original is None:
                    file.unlink()
                else:
                    file.write_bytes(original)
            repo.switch("main")
            blocked()
            repo.switch(work)
            for ref in ("refs/heads/" + work, "refs/heads/destination", batch["details"]["checkpoints"][0]["retained_ref"]):
                old = repo.rev_parse(ref)
                repo.git("update-ref", ref, f.target)
                blocked()
                repo.git("update-ref", ref, old)
            with database(f) as db:
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute("INSERT INTO batches SELECT 'second',project_id,'retired',authority_json,"
                               "authority_sha256,'unfinished',details_json FROM batches WHERE rowid=81")
                db.rollback()
                db.execute("UPDATE accepted_state SET value_json=replace(value_json,'previous','changed')")
                db.commit()
                blocked()
                db.execute("UPDATE accepted_state SET value_json=?", (frozen["accepted_state"][0][2],))
                db.commit()
            self.assertEqual(retire(f, batch)[0], 0)
            native.stop_client.assert_not_called()

    def test_ignored_destination_collision_preserves_operator_file(self):
        with DirectedFixture(conflict=False) as f:
            repo = f.repository
            repo.switch("remove", create_from=f.endpoint)
            repo.remove("AGENTS.md")
            repo.write(".gitignore", b"node_modules/\nAGENTS.md\n")
            end = repo.commit("stop tracking instructions")
            repo.switch("main")
            f.config.update(endpoint=end, ultimate_target=end)
            f.frozen_references()
            f.write_config()
            self.assertEqual(f.command("init")[0], 1)
            batch = f.batch()
            repo.write("AGENTS.md", b"operator\n")
            before = snapshot(f)
            code, refused = retire(f, batch)
            self.assertEqual(code, 3, refused)
            self.assertEqual(refused["blocker"]["code"], "GIT_COMMAND_FAILED")
            self.assertEqual((repo.path / "AGENTS.md").read_bytes(), b"operator\n")
            after = snapshot(f)
            self.assertEqual(after["refs"], before["refs"])
            self.assertEqual(after["branch"], before["branch"])
            self.assertEqual(after["effects"][-1][3:5], ("retire", "pending"))
