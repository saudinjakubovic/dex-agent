"""Dex Agent v1.1.0 - undo/trash/backups."""
import json
import os
import shutil
import time
from pathlib import Path

from guard import guard_path
from registry import tool

DEX_HOME = Path(os.environ.get("USERPROFILE", ".")) / ".dex"
TRASH = DEX_HOME / "trash"
BACKUPS = DEX_HOME / "backups"
TRASH.mkdir(parents=True, exist_ok=True)
BACKUPS.mkdir(parents=True, exist_ok=True)


def trash_path(path):
    p = Path(path)
    if not p.exists():
        return None
    ts = int(time.time())
    dest = TRASH / f"{ts}_{p.name}"
    try:
        shutil.move(str(p), str(dest))
        return str(dest)
    except Exception:
        return None


def backup_file(path):
    p = Path(path)
    if not p.exists():
        return None
    ts = int(time.time())
    dest = BACKUPS / f"{ts}_{p.name}"
    try:
        shutil.copy2(str(p), str(dest))
        return str(dest)
    except Exception:
        return None


@tool("undo_last", "Undo the last reversible action (delete_folder, write_file overwrite, registry write)", {}, destructive=True, category="core")
def undo_last():
    from db import DB
    db = DB()
    row = db.last_reversible()
    if not row:
        return {"ok": False, "error": "nothing to undo"}
    log_id, tool_name, args, undo_raw = row
    try:
        undo_data = json.loads(undo_raw) if undo_raw else {}
    except Exception:
        undo_data = {}
    if not undo_data:
        return {"ok": False, "error": "undo data missing"}
    try:
        if tool_name == "delete_folder":
            trash = undo_data.get("trash_path")
            original = undo_data.get("original_path")
            if trash and Path(trash).exists():
                shutil.move(trash, original)
                db.mark_undone(log_id)
                return {"ok": True, "restored": original, "from_trash": trash}
            return {"ok": False, "error": "trash item not found"}
        if tool_name == "write_file":
            backup = undo_data.get("backup_path")
            original = undo_data.get("original_path")
            if backup and Path(backup).exists():
                shutil.copy2(backup, original)
                db.mark_undone(log_id)
                return {"ok": True, "restored": original, "from_backup": backup}
            return {"ok": False, "error": "backup not found"}
        if tool_name == "reg_write":
            key = undo_data.get("key")
            name = undo_data.get("name")
            old_val = undo_data.get("old_value")
            if key and name and old_val is not None:
                return {"ok": True, "note": "manual restore needed", "key": key, "name": name, "old_value": old_val}
        return {"ok": False, "error": f"undo not supported for {tool_name}"}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@tool("undo_log", "List last 20 reversible actions with undo state", {}, category="core")
def undo_log():
    from db import DB
    db = DB()
    rows = []
    try:
        cur = db.conn.execute("SELECT id, ts, tool, args, undone FROM actions WHERE reversible=1 ORDER BY id DESC LIMIT 20")
        for r in cur.fetchall():
            rows.append({"id": r[0], "ts": r[1], "tool": r[2], "args": r[3], "undone": bool(r[4])})
    except Exception as e:
        return {"ok": False, "error": str(e)}
    return {"ok": True, "count": len(rows), "actions": rows}
