"""Dex Agent v1.1.0 - session recording + export_session."""
import json
import os
import time
from pathlib import Path
from registry import tool

SESSIONS = Path(os.environ.get("USERPROFILE", ".")) / ".dex" / "sessions"
SESSIONS.mkdir(parents=True, exist_ok=True)
_CURRENT = SESSIONS / f"session_{int(time.time())}.json"


@tool("export_session", "Export current session actions as JSON", {}, category="core")
def export_session():
    from db import DB
    db = DB()
    rows = db.export_last(500)
    data = {"ts": time.time(), "actions": rows}
    out = SESSIONS / f"export_{int(time.time())}.json"
    out.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return {"ok": True, "path": str(out), "count": len(rows)}
