"""Repository-local journal and content-addressed evidence."""

from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import time
from uuid import uuid4

from ..outcomes import Hold, SecurityViolation


def hold(code, message, next_action="reconcile the recorded evidence before resuming"):
    raise Hold(message, code=code, stage="directed", next_action=next_action)


def canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(data):
    return sha256(data).hexdigest()


def identity(value):
    return digest(canonical(value).encode())


def unique_json(data):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("duplicate JSON key")
        return result

    def invalid(value):
        raise ValueError(f"invalid JSON constant {value}")

    return json.loads(data, object_pairs_hook=unique, parse_constant=invalid)


def state_directory(layout):
    return layout.common_dir / "forksync-directed"


def refuse_directed_owner(lock):
    lock.require_held()
    path = state_directory(lock.layout)
    if path.is_symlink() or (path / "state.db").is_symlink():
        hold("DIRECTED_STATE_UNTRUSTED", "directed state traverses a symlink")
    if (path / "state.db").is_file():
        with DirectedStore(lock.layout) as store:
            if store.batch() is None:
                return
        hold("DIRECTED_REPOSITORY_OWNED", "this repository is owned by directed maintenance",
             "use forksync status or forksync directed resume")


def protected_bytes(path):
    path = Path(path)
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"expected a regular file without symlink traversal: {path}")
    return path.read_bytes()


def write_once(path, data):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.parent.resolve() != path.parent:
        raise ValueError(f"unexpected evidence directory: {path.parent}")
    if not path.exists() and not path.is_symlink():
        temporary = path.parent / f".{uuid4().hex}"
        try:
            with os.fdopen(os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            try:
                os.link(temporary, path)
            except FileExistsError:
                pass
            directory_fd = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        finally:
            temporary.unlink()
    if protected_bytes(path) != data:
        raise SecurityViolation("durable evidence differs from the original", code="DIRECTED_EVIDENCE_CHANGED",
                                stage="directed")
    return {"path": str(path), "sha256": digest(data)}


def read_evidence(ref):
    data = protected_bytes(Path(ref["path"]))
    if digest(data) != ref["sha256"]:
        raise SecurityViolation("durable evidence failed its digest check", code="DIRECTED_EVIDENCE_CHANGED",
                                stage="directed")
    return data


BATCH_TABLE = """
CREATE TABLE IF NOT EXISTS batches (
    batch_id TEXT PRIMARY KEY, project_id TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('active','hold','accepted','retired')),
    authority_json TEXT NOT NULL, authority_sha256 TEXT NOT NULL,
    next_operation TEXT NOT NULL, details_json TEXT NOT NULL
);
"""
BATCH_INDEX = """
CREATE UNIQUE INDEX IF NOT EXISTS unresolved_batch ON batches ((1))
    WHERE status NOT IN ('accepted','retired') OR next_operation != 'done';
"""
SCHEMA = BATCH_TABLE + BATCH_INDEX + """
CREATE TABLE IF NOT EXISTS effects (
    effect_id TEXT PRIMARY KEY, batch_id TEXT NOT NULL REFERENCES batches,
    kind TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN
        ('pending','completed','abandoned_not_dispatched')),
    intent_json TEXT NOT NULL, observed_json TEXT,
    created_at REAL NOT NULL, completed_at REAL
);
CREATE UNIQUE INDEX IF NOT EXISTS pending_effect ON effects ((1)) WHERE status = 'pending';
CREATE TABLE IF NOT EXISTS accepted_state (
    project_id TEXT PRIMARY KEY, value_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS local_state (
    key TEXT PRIMARY KEY, value_json TEXT NOT NULL
);
"""


class DirectedStore:
    def __init__(self, layout, *, lock=None):
        self.root = state_directory(layout)
        self.lock = lock
        if self.root.is_symlink():
            hold("DIRECTED_STATE_UNTRUSTED", "directed state directory is a symlink")
        path = self.root / "state.db"
        if path.is_symlink():
            hold("DIRECTED_STATE_UNTRUSTED", "directed state database is a symlink")
        # FSD1 belongs to Scala. Check the fixed SQLite application ID
        # before opening a writer, upgrading tables or decoding any rows.
        if path.is_file():
            with path.open("rb") as existing:
                if existing.read(72)[68:] == b"FSD1":
                    hold("DIRECTED_FOREIGN_BATCH", "Scala owns this directed journal. Use forksync-scala status",
                         "run forksync-scala status in the maintenance checkout")
        if lock is None:
            self.db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
        else:
            lock.require_held(layout)
            self.root.mkdir(mode=0o700, exist_ok=True)
            self.db = sqlite3.connect(path, isolation_level=None)
            self.db.execute("PRAGMA foreign_keys=ON")
            try:
                schema = self.db.execute("SELECT sql FROM sqlite_master WHERE name='batches'").fetchone()
                if schema and "check(statusin('active','hold','accepted'))" in "".join(schema[0].lower().split()):
                    self._allow_retirement()
                self.db.executescript(SCHEMA)
            except BaseException:
                self.db.close()
                raise
        self.db.row_factory = sqlite3.Row

    def _allow_retirement(self):
        # Disable FK enforcement before BEGIN. Renaming the old table would
        # redirect effects to it. Explicit rowids preserve batch() ordering.
        self.db.execute("PRAGMA foreign_keys=OFF")
        try:
            with self.transaction():
                self.db.execute(BATCH_TABLE.replace("IF NOT EXISTS batches", "replacement_batches"))
                columns = "rowid,batch_id,project_id,status,authority_json,authority_sha256,next_operation,details_json"
                self.db.execute(f"INSERT INTO replacement_batches ({columns}) SELECT {columns} FROM batches")
                self.db.execute("DROP TABLE batches")
                self.db.execute("ALTER TABLE replacement_batches RENAME TO batches")
                self.db.execute(BATCH_INDEX)
                if self.db.execute("PRAGMA foreign_key_check").fetchone():
                    hold("DIRECTED_JOURNAL_INVALID", "batch rebuild would leave broken foreign keys")
        finally:
            self.db.execute("PRAGMA foreign_keys=ON")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.db.close()

    @contextmanager
    def transaction(self):
        if self.lock is None:
            raise RuntimeError("read-only directed store")
        self.lock.require_held()
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def batch(self, batch_id=None):
        if batch_id is None:
            row = self.db.execute("SELECT * FROM batches ORDER BY rowid DESC LIMIT 1").fetchone()
        else:
            row = self.db.execute("SELECT * FROM batches WHERE batch_id=?", (batch_id,)).fetchone()
        if row is None:
            return None
        batch = dict(row)
        batch["authority"] = unique_json(batch.pop("authority_json"))
        if identity(batch["authority"]) != batch["authority_sha256"]:
            hold("DIRECTED_AUTHORITY_CHANGED", "frozen authority does not match its digest")
        batch["details"] = unique_json(batch.pop("details_json"))
        return batch

    def create(self, batch_id, authority, details):
        with self.transaction():
            try:
                self.db.execute("INSERT INTO batches VALUES (?, ?, 'active', ?, ?, 'destination_init', ?)",
                                (batch_id, authority["config"]["project_id"], canonical(authority),
                                 identity(authority), canonical(details)))
            except sqlite3.IntegrityError:
                hold("DIRECTED_BATCH_EXISTS", "a directed batch is already unresolved", "resume the existing batch")
        return self.batch(batch_id)

    def _save(self, batch):
        self.db.execute("UPDATE batches SET status=?, next_operation=?, details_json=? WHERE batch_id=?",
                        (batch["status"], batch["next_operation"], canonical(batch["details"]), batch["batch_id"]))

    def save(self, batch):
        with self.transaction():
            self._save(batch)

    def pending(self):
        row = self.db.execute("SELECT * FROM effects WHERE status='pending'").fetchone()
        if row is None:
            return None
        effect = dict(row)
        effect["intent"] = unique_json(effect.pop("intent_json"))
        return effect

    def latest_launch(self, batch_id):
        # A replacement launch is journaled inside its session or prompt effect.
        row = self.db.execute("""
            SELECT effect_id FROM effects WHERE batch_id=? AND status='completed'
            AND (kind='runtime_start' OR json_type(intent_json, '$.reopen.runtime')='object')
            ORDER BY rowid DESC LIMIT 1
        """, (batch_id,)).fetchone()
        if not row:
            hold("DIRECTED_RUNTIME_IDENTITY_CHANGED", "no completed launch for this batch")
        return self.effect(row["effect_id"])

    def effect(self, effect_id):
        row = self.db.execute("SELECT * FROM effects WHERE effect_id=?", (effect_id,)).fetchone()
        if row is None:
            return None
        effect = dict(row)
        effect["intent"] = unique_json(effect.pop("intent_json"))
        effect["observed"] = unique_json(effect.pop("observed_json")) if effect["observed_json"] else None
        return effect

    def begin(self, batch, kind, intent):
        effect_id = uuid4().hex
        with self.transaction():
            try:
                self.db.execute(
                    "INSERT INTO effects VALUES (?, ?, ?, 'pending', ?, NULL, ?, NULL)",
                    (effect_id, batch["batch_id"], kind, canonical(intent), time.time()),
                )
            except sqlite3.IntegrityError:
                hold("DIRECTED_PENDING_EFFECT", "an external effect is already unresolved")
            self._save(batch)
        return self.pending()

    def amend_intent(self, effect, intent):
        # Add an observed intermediate identity before the next part of the same effect.
        with self.transaction():
            changed = self.db.execute("UPDATE effects SET intent_json=? WHERE effect_id=? AND status='pending'",
                                      (canonical(intent), effect["effect_id"]))
            if changed.rowcount != 1:
                raise RuntimeError("cannot amend a resolved effect")
        effect["intent"] = intent

    def authorize_validation_launch(self, batch, effect):
        """Charge once, atomically with the last durable boundary before Popen."""
        intent = dict(effect["intent"], phase="launch_possible")
        with self.transaction():
            changed = self.db.execute(
                """UPDATE effects SET intent_json=? WHERE effect_id=? AND batch_id=?
                   AND kind='validation' AND status='pending' AND intent_json=?
                   AND json_extract(intent_json, '$.phase')='preparing'""",
                (canonical(intent), effect["effect_id"], batch["batch_id"], canonical(effect["intent"])))
            if changed.rowcount != 1:
                raise RuntimeError("validation no longer in preparation")
            batch["details"]["consumption"]["validation_runs"] += 1
            batch["details"].pop("validation_restart_of", None)
            self._save(batch)
        effect["intent"] = intent

    def complete(self, batch, effect, observed, *, accepted=None, abandoned=False):
        with self.transaction():
            if effect["kind"] == "retire":
                self.require_accepted(batch["project_id"], effect["intent"]["accepted_sha256"])
            status = "abandoned_not_dispatched" if abandoned else "completed"
            changed = self.db.execute(
                "UPDATE effects SET status=?, observed_json=?, completed_at=? WHERE effect_id=? AND status='pending'",
                (status, canonical(observed), time.time(), effect["effect_id"]),
            )
            if changed.rowcount != 1 or effect["batch_id"] != batch["batch_id"]:
                raise RuntimeError("cannot complete a different or resolved effect")
            if accepted is not None:
                self.db.execute("INSERT OR REPLACE INTO accepted_state VALUES (?, ?)",
                                (batch["project_id"], canonical(accepted)))
            self._save(batch)

    def require_accepted(self, project_id, expected_sha256):
        # Guard the exact stored bytes, including the absence of a first acceptance.
        value = self.accepted_json(project_id)
        if (digest(value.encode()) if value is not None else None) != expected_sha256:
            hold("DIRECTED_ACCEPTED_CHANGED", "accepted state changed during retirement")

    def accepted_json(self, project_id):
        row = self.db.execute("SELECT value_json FROM accepted_state WHERE project_id=?", (project_id,)).fetchone()
        return row[0] if row else None

    def accepted(self, project_id):
        value = self.accepted_json(project_id)
        return unique_json(value) if value is not None else None

    def local_get(self, key):
        """Read per-repository confirmed settings/evidence, independent of run history."""
        try:
            row = self.db.execute("SELECT value_json FROM local_state WHERE key=?", (key,)).fetchone()
        except sqlite3.OperationalError:
            return None
        return unique_json(row[0]) if row is not None else None

    def local_set(self, key, value):
        with self.transaction():
            self.db.execute("INSERT INTO local_state VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value_json=excluded.value_json",
                            (key, canonical(value)))

    def local_delete(self, key):
        with self.transaction():
            self.db.execute("DELETE FROM local_state WHERE key=?", (key,))

    def receipt(self, batch_id, data, suffix="json"):
        return write_once(self.root / "receipts" / batch_id / f"{digest(data)}.{suffix}", data)
