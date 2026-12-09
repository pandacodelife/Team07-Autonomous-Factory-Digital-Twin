"""Local transactional persistence and CSV export."""
import csv
import io
import json
import sqlite3
from contextlib import closing


class RunStore:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, payload TEXT NOT NULL)")

    def save(self, run):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO runs VALUES (?, ?)", (run["run_id"], json.dumps(run)))

    def get(self, run_id):
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT payload FROM runs WHERE id = ?", (run_id,)).fetchone()
        return json.loads(row[0]) if row else None


def events_csv(run):
    stream = io.StringIO(newline="")
    fields = ["run_id", "event_id", "time_min", "sequence", "event_type", "job_id", "resource_id", "state_version"]
    writer = csv.DictWriter(stream, fieldnames=fields)
    writer.writeheader()
    writer.writerows(run["events"])
    return stream.getvalue()
