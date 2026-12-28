"""Dex Agent v1.1.0 - SQLite log with undo_data column + export."""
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
    undone INTEGER NOT NULL DEFAULT 0,
    undo_data TEXT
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
                             ("undone", "INTEGER NOT NULL DEFAULT 0"),
                             ("undo_data", "TEXT")):
                if col not in cols:
                    self.conn.execute(f"ALTER TABLE actions ADD COLUMN {col} {typ}")
        except Exception:
            self.conn.executescript("DROP TABLE IF EXISTS actions;" + SCHEMA)
        self.conn.commit()

    def log(self, tool, args, ok, dry_run, error=None, result=None, duration_ms=0, reversible=False, undo_data=None):
        try:
            cur = self.conn.execute(
                "INSERT INTO actions (ts, tool, args, ok, dry_run, error, result, duration_ms, reversible, undo_data) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (time.time(), tool, str(args), 1 if ok else 0, 1 if dry_run else 0,
                 error, str(result)[:4000], int(duration_ms), 1 if reversible else 0,
                 json.dumps(undo_data) if undo_data else None),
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

    def last_reversible(self):
        try:
            row = self.conn.execute(
                "SELECT id, tool, args, undo_data FROM actions WHERE reversible=1 AND undone=0 AND undo_data IS NOT NULL ORDER BY id DESC LIMIT 1"
            ).fetchone()
            return row
        except Exception:
            return None

    def mark_undone(self, log_id):
        try:
            self.conn.execute("UPDATE actions SET undone = 1 WHERE id = ?", (log_id,))
            self.conn.commit()
            return True
        except Exception:
            return False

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
