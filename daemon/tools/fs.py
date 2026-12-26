"""Dex Agent v0.4.2 - filesystem tools (guarded, smart find_file)."""
import os
import shutil
import string
import time
import zipfile
from pathlib import Path
from guard import guard_path, is_system_path
from registry import tool

SKIP = {"windows", "system32", "syswow64", "winsxs", "$recycle.bin", "programdata", "node_modules", ".git", "appdata"}


def _find_file_scan(pat, base, max_seconds=20):
    pat_clean = (pat or "*").lower().replace("*", "")
    hits = []
    t0 = time.time()
    for dirpath, dirnames, filenames in os.walk(base):
        if time.time() - t0 > max_seconds:
            break
        dirnames[:] = [d for d in dirnames if d.lower() not in SKIP and not is_system_path(os.path.join(dirpath, d))]
        for f in filenames:
            if pat_clean in f.lower():
                hits.append(os.path.join(dirpath, f))
                if len(hits) >= 100:
                    return hits
    return hits


@tool("read_file", "Read a file", {"path": "string"}, category="fs")
def read_file(path):
    guard_path(path, "read")
    c = Path(path).read_text(encoding="utf-8", errors="replace")
    return {"path": path, "content": c[:12000], "truncated": len(c) > 12000}


@tool("write_file", "Write a file", {"path": "string", "content": "string"}, destructive=True, category="fs")
def write_file(path, content):
    guard_path(path, "write")
    p = Path(path); p.parent.mkdir(parents=True, exist_ok=True); p.write_text(content, encoding="utf-8")
    return {"ok": True, "written": str(p), "bytes": len(content)}


@tool("list_dir", "List directory contents", {"path": "string"}, category="fs")
def list_dir(path):
    guard_path(path, "list")
    entries = []
    for e in Path(path).iterdir():
        try: entries.append({"name": e.name, "is_dir": e.is_dir(), "size": e.stat().st_size if e.is_file() else 0})
        except Exception: pass
    return {"path": path, "entries": entries[:200]}


@tool("stat_path", "Stat a path", {"path": "string"}, category="fs")
def stat_path(path):
    guard_path(path, "stat")
    p = Path(path)
    if not p.exists(): return {"exists": False}
    st = p.stat()
    return {"exists": True, "size": st.st_size, "mtime": st.st_mtime, "is_dir": p.is_dir()}


@tool("delete_folder", "Delete a folder (dry-run default)", {"path": "string", "dry_run": "bool?"}, destructive=True, category="fs")
def delete_folder(path=None, folder=None, dry_run=True):
    target = path or folder
    if not target:
        return {"ok": False, "error": "missing path"}
    guard_path(target, "delete")
    p = Path(target)
    if not p.exists(): return {"exists": False}
    if dry_run:
        size = sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) if p.is_dir() else p.stat().st_size
        return {"dry_run": True, "would_delete": str(p), "bytes": size}
    shutil.rmtree(p) if p.is_dir() else p.unlink()
    return {"ok": True, "deleted": str(p)}


@tool("find_file", "Find files by name pattern across PC", {"pattern": "string", "root": "string?"}, category="fs")
def find_file(pattern="*", root=None, path=None, query=None, name=None):
    pat = pattern or query or name or "*"
    base = root or path or os.path.expandvars(r"%USERPROFILE%")
    guard_path(base, "read")
    hits = _find_file_scan(pat, base)
    return {"root": base, "pattern": pat, "count": len(hits), "matches": hits}


@tool("zip_folder", "Zip a folder", {"path": "string", "out": "string?"}, category="fs")
def zip_folder(path, out=None):
    guard_path(path, "read")
    p = Path(path); out_zip = Path(out) if out else p.with_suffix(".zip")
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in p.rglob("*"):
            if f.is_file(): zf.write(f, f.relative_to(p))
    return {"ok": True, "zipped": str(out_zip), "bytes": out_zip.stat().st_size}


@tool("unzip_file", "Unzip a zip file", {"zip_path": "string", "dest": "string?"}, category="fs")
def unzip_file(zip_path, dest=None):
    guard_path(zip_path, "read")
    dest_dir = Path(dest) if dest else Path(zip_path).with_suffix("")
    dest_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as zf: zf.extractall(dest_dir)
    return {"ok": True, "extracted_to": str(dest_dir)}


@tool("scan_junk", "Scan temp/cache junk", {"paths": "array?"}, category="clean")
def scan_junk(paths=None):
    candidates = paths or [os.path.expandvars(r"%TEMP%"), os.path.expandvars(r"%LOCALAPPDATA%\Temp")]
    total = items = 0
    for c in candidates:
        p = Path(c)
        if not p.exists(): continue
        for root, _, files in os.walk(p):
            for f in files:
                try: total += (Path(root)/f).stat().st_size; items += 1
                except Exception: pass
    return {"junk_bytes": total, "junk_mb": round(total/1048576, 1), "items": items}


@tool("disk_report", "Per-folder size breakdown", {}, category="clean")
def disk_report():
    root = Path(os.path.expandvars(r"%USERPROFILE%"))
    out = []
    for e in root.iterdir():
        try:
            if e.is_dir() and not e.is_symlink():
                size = sum(f.stat().st_size for f in e.rglob("*") if f.is_file())
                out.append({"folder": e.name, "mb": round(size/1048576, 1)})
        except Exception: pass
    out.sort(key=lambda x: x["mb"], reverse=True)
    return {"folders": out[:20]}


@tool("list_large_files", "Find large files", {"path": "string", "min_mb": "number?"}, category="clean")
def list_large_files(path=None, root=None, min_mb=100):
    base = path or root or os.path.expandvars(r"%USERPROFILE%")
    guard_path(base, "read")
    out = []
    for f in Path(base).rglob("*"):
        try:
            if f.is_file() and f.stat().st_size > min_mb * 1048576:
                out.append({"path": str(f), "mb": round(f.stat().st_size/1048576, 1)})
                if len(out) >= 100: break
        except Exception: pass
    return {"files": out}