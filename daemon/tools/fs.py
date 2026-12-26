import os, shutil
from pathlib import Path
from guard import guard_path
from registry import tool

@tool("read_file", "Read a file", {"path": "string"})
def read_file(path):
    guard_path(path, "read")
    return {"content": Path(path).read_text(encoding="utf-8", errors="replace")}

@tool("write_file", "Write a file", {"path": "string", "content": "string"}, destructive=True)
def write_file(path, content):
    guard_path(path, "write")
    p = Path(path); p.parent.mkdir(parents=True, exist_ok=True); p.write_text(content, encoding="utf-8")
    return {"written": str(p), "bytes": len(content)}

@tool("list_dir", "List a directory", {"path": "string"})
def list_dir(path):
    guard_path(path, "list")
    return {"entries": [e.name for e in Path(path).iterdir()]}

@tool("stat_path", "Stat a path", {"path": "string"})
def stat_path(path):
    guard_path(path, "stat")
    p = Path(path)
    if not p.exists(): return {"exists": False}
    st = p.stat()
    return {"exists": True, "size": st.st_size, "mtime": st.st_mtime, "is_dir": p.is_dir()}

@tool("delete_folder", "Delete a folder", {"path": "string", "dry_run": "bool"}, destructive=True)
def delete_folder(path, dry_run=True):
    guard_path(path, "delete")
    p = Path(path)
    if not p.exists(): return {"exists": False}
    if dry_run: return {"dry_run": True, "would_delete": str(p)}
    shutil.rmtree(p)
    return {"deleted": str(p)}

@tool("scan_junk", "Scan temp/cache junk", {"paths": "array?"})
def scan_junk(paths=None):
    candidates = paths or [os.path.expandvars(r"%TEMP%"), os.path.expandvars(r"%LOCALAPPDATA%\Temp")]
    total = items = 0
    for c in candidates:
        p = Path(c)
        if not p.exists(): continue
        for root, _, files in os.walk(p):
            for f in files:
                try: total += (Path(root) / f).stat().st_size; items += 1
                except Exception: pass
    return {"junk_bytes": total, "items": items}
