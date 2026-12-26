"""Dex Agent v0.5.0 - real junk scan, broken shortcuts, dns flush."""
import os
import subprocess
from pathlib import Path
from registry import tool

SAFE_JUNK_DIRS = [
    ("temp_user", os.path.expandvars(r"%TEMP%")),
    ("temp_local", os.path.expandvars(r"%LOCALAPPDATA%\Temp")),
    ("crash_dumps", os.path.expandvars(r"%LOCALAPPDATA%\CrashDumps")),
    ("brave_cache", os.path.expandvars(r"%LOCALAPPDATA%\BraveSoftware\Brave-Browser\User Data\Default\Cache")),
    ("chrome_cache", os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\User Data\Default\Cache")),
    ("edge_cache", os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\User Data\Default\Cache")),
]


def _dir_size(p: Path):
    total = items = 0
    if not p.exists():
        return 0, 0
    for root, _, files in os.walk(p):
        for f in files:
            try:
                total += (Path(root) / f).stat().st_size
                items += 1
            except Exception:
                pass
    return total, items


@tool("scan_junk", "Detailed scan of safe Windows junk folders with sizes", {}, category="clean")
def scan_junk():
    results = []
    grand_total = grand_items = 0
    for label, path in SAFE_JUNK_DIRS:
        p = Path(path)
        if not p.exists():
            continue
        size, items = _dir_size(p)
        if size > 0:
            results.append({"label": label, "path": str(p), "mb": round(size / 1048576, 2), "items": items})
            grand_total += size
            grand_items += items
    results.sort(key=lambda x: x["mb"], reverse=True)
    return {"junk_mb": round(grand_total / 1048576, 2), "items": grand_items, "folders": results}


@tool("find_broken_shortcuts", "Find broken Start Menu/Desktop shortcuts pointing to missing files", {}, category="clean")
def find_broken_shortcuts():
    broken = []
    roots = [
        os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs"),
        r"C:\ProgramData\Microsoft\Windows\Start Menu\Programs",
        os.path.expandvars(r"%USERPROFILE%\Desktop"),
    ]
    roots = [r for r in roots if os.path.exists(r)]
    ps = (
        "$sh = New-Object -ComObject WScript.Shell; "
        "Get-ChildItem -Path '" + "','".join(roots) + "' -Filter *.lnk -Recurse -ErrorAction SilentlyContinue | "
        "ForEach-Object { $t = $sh.CreateShortcut($_.FullName).TargetPath; "
        "if ($t -and -not (Test-Path $t)) { Write-Output ($_.FullName + '|' + $t) } }"
    )
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=30)
        for line in r.stdout.splitlines():
            if "|" in line:
                lnk, target = line.split("|", 1)
                broken.append({"shortcut": lnk.strip(), "missing_target": target.strip()})
    except Exception as e:
        return {"ok": False, "error": str(e)}
    return {"count": len(broken), "broken": broken[:50]}


@tool("dns_flush", "Flush Windows DNS cache", {}, category="sys")
def dns_flush():
    r = subprocess.run("ipconfig /flushdns", shell=True, capture_output=True, text=True, timeout=15)
    return {"exit": r.returncode, "stdout": r.stdout[:1000], "stderr": r.stderr[:500]}
