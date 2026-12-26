"""Dex Agent - SQLite action log."""
import sqlite3
import time
from pathlib import Path
from config import CONFIG

SCHEMA = """
CREATE TABLE IF NOT EXISTS actions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL NOT NULL,
    tool TEXT NOT NULL,
    args TEXT,
    ok INTEGER NOT NULL,
    dry_run INTEGER NOT NULL DEFAULT 0,
    error TEXT,
    result TEXT,
    reversible INTEGER NOT NULL DEFAULT 0,
    undone INTEGER NOT NULL DEFAULT 0
);
"""


class DB:
    def __init__(self, path=None):
        self.path = path or CONFIG.db_path
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.path, check_same_thread=False)
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def log(self, tool, args, ok, dry_run, error=None, result=None, reversible=False):
        cur = self.conn.execute(
            "INSERT INTO actions (ts, tool, args, ok, dry_run, error, result, reversible) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (time.time(), tool, str(args), 1 if ok else 0, 1 if dry_run else 0, error, str(result), 1 if reversible else 0),
        )
        self.conn.commit()
        return cur.lastrowid

    def get(self, log_id):
        return self.conn.execute("SELECT * FROM actions WHERE id = ?", (log_id,)).fetchone()

    def mark_undone(self, log_id):
        self.conn.execute("UPDATE actions SET undone = 1 WHERE id = ?", (log_id,))
        self.conn.commit()
