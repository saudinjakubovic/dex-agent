"""Dex Agent v0.8.8 - SQLite log with auto-migration + export."""
import json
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
    duration_ms INTEGER NOT NULL DEFAULT 0,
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
        try:
            cols = {row[1] for row in self.conn.execute("PRAGMA table_info(actions)").fetchall()}
            for col, typ in (("duration_ms", "INTEGER NOT NULL DEFAULT 0"),
                             ("reversible", "INTEGER NOT NULL DEFAULT 0"),
                             ("undone", "INTEGER NOT NULL DEFAULT 0")):
                if col not in cols:
                    self.conn.execute(f"ALTER TABLE actions ADD COLUMN {col} {typ}")
        except Exception:
            self.conn.executescript("DROP TABLE IF EXISTS actions;" + SCHEMA)
        self.conn.commit()

    def log(self, tool, args, ok, dry_run, error=None, result=None, duration_ms=0, reversible=False):
        try:
            cur = self.conn.execute(
                "INSERT INTO actions (ts, tool, args, ok, dry_run, error, result, duration_ms, reversible) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (time.time(), tool, str(args), 1 if ok else 0, 1 if dry_run else 0,
                 error, str(result)[:4000], int(duration_ms), 1 if reversible else 0),
            )
            self.conn.commit()
            return cur.lastrowid
        except Exception:
            return 0

    def get(self, log_id):
        try:
            return self.conn.execute("SELECT * FROM actions WHERE id = ?", (log_id,)).fetchone()
        except Exception:
            return None

    def export_last(self, limit=200):
        cur = self.conn.execute(
            "SELECT id, ts, tool, args, ok, dry_run, error, duration_ms FROM actions ORDER BY id DESC LIMIT ?",
            (int(limit),),
        )
        rows = []
        for r in cur.fetchall():
            rows.append({
                "id": r[0], "ts": r[1], "tool": r[2], "args": r[3],
                "ok": bool(r[4]), "dry_run": bool(r[5]), "error": r[6], "duration_ms": r[7],
            })
        return rows
