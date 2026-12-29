import sqlite3
import time
from contextlib import closing

from .domain import Job

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY,
    payload TEXT NOT NULL,
    state TEXT NOT NULL CHECK(state IN ('queued','printing','done','cancelled')),
    started INTEGER,
    closed INTEGER
);
CREATE UNIQUE INDEX IF NOT EXISTS one_machine ON jobs(state) WHERE state='printing';
"""

TRANSITIONS = {
    "start": ("queued", "printing"),
    "finish": ("printing", "done"),
    "cancel": ("queued", "cancelled"),
}


class Conflict(Exception):
    pass


class Store:
    def __init__(self, path, demo):
        self.path = path
        with closing(self.connect()) as db, db:
            db.executescript(SCHEMA)
            db.execute("BEGIN IMMEDIATE")
            if demo and not db.execute("SELECT 1 FROM jobs LIMIT 1").fetchone():
                self._seed(db)

    def connect(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        return db

    def _seed(self, db):
        samples = [
            ("Vaso Espiral", "PLA", 0, 186, 320),
            ("Cachepô Ondas", "PETG", 1, 142, 215),
            ("Engrenagem M14", "ABS", 2, 48, 85),
            ("Porta-lápis Nórdico", "PLA", 3, 115, 165),
            ("Vaso Aurora", "PLA", 0, 230, 385),
        ]
        for name, filament, model, grams, minutes in samples:
            job = Job(name=name, filament=filament, model=model, grams=grams,
                      minutes=minutes, kg_cents=11000, hour_cents=450, markup=60)
            db.execute("INSERT INTO jobs(payload,state) VALUES (?, 'queued')",
                       (job.model_dump_json(),))
        db.execute("UPDATE jobs SET state='printing', started=? WHERE id=1",
                   (int(time.time()) - 192 * 60,))

    def list_jobs(self):
        with closing(self.connect()) as db:
            rows = db.execute("SELECT * FROM jobs ORDER BY id").fetchall()
        result = []
        for row in rows:
            data = dict(row)
            job = Job.model_validate_json(data.pop("payload"))
            result.append({**data, **job.model_dump(), "quote": job.quote()})
        return result

    def add(self, job):
        with closing(self.connect()) as db, db:
            return db.execute("INSERT INTO jobs(payload,state) VALUES (?, 'queued')",
                              (job.model_dump_json(),)).lastrowid

    def change(self, job_id, action):
        before, after = TRANSITIONS[action]
        now = int(time.time())
        try:
            with closing(self.connect()) as db, db:
                db.execute("BEGIN IMMEDIATE")
                row = db.execute("SELECT state FROM jobs WHERE id=?", (job_id,)).fetchone()
                if not row:
                    raise KeyError(job_id)
                if row["state"] != before:
                    raise Conflict("A etapa mudou. Confira a lista atualizada.")
                db.execute("""
                    UPDATE jobs SET state=?, started=COALESCE(started, ?), closed=?
                    WHERE id=?
                """, (after, now if action == "start" else None,
                      None if action == "start" else now, job_id))
        except sqlite3.IntegrityError as exc:
            raise Conflict("Conclua a impressão em andamento antes de iniciar outra.") from exc
