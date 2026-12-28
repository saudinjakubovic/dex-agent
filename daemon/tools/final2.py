"""Dex Agent v1.1.0 - execute_plan, memory, health score, suggest fixes, annotate screenshot, update check."""
import json
import os
import subprocess
import time
from pathlib import Path

import psutil
from registry import tool, get, list_names

MEMORY_FILE = Path(os.environ.get("USERPROFILE", ".")) / ".dex" / "memory.json"
MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)


def _load_memory():
    if MEMORY_FILE.exists():
        try:
            return json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _save_memory(m):
    MEMORY_FILE.write_text(json.dumps(m, indent=2), encoding="utf-8")


@tool("remember", "Store a key/value memory on this PC", {"key": "string", "value": "string"}, category="core")
def remember(key, value):
    m = _load_memory()
    m[key] = {"value": value, "ts": time.time()}
    _save_memory(m)
    return {"ok": True, "remembered": key}


@tool("recall", "Recall memory by key or list all", {"key": "string?"}, category="core")
def recall(key=None):
    m = _load_memory()
    if key:
        item = m.get(key)
        if not item:
            return {"ok": False, "error": "not found", "key": key}
        return {"ok": True, "key": key, "value": item["value"]}
    return {"ok": True, "memory": m}


@tool("execute_plan", "Run a batch of tool calls sequentially; stop on error", {"steps": "array", "stop_on_error": "bool?"}, category="core")
def execute_plan(steps, stop_on_error=True):
    import asyncio
    results = []
    for i, step in enumerate(steps or []):
        if not isinstance(step, dict):
            results.append({"step": i, "ok": False, "error": "invalid step"})
            if stop_on_error:
                break
            continue
        name = step.get("tool")
        args = step.get("args") or {}
        t = get(name)
        if not t:
            results.append({"step": i, "tool": name, "ok": False, "error": "unknown_tool"})
            if stop_on_error:
                break
            continue
        try:
            res = t["fn"](**args)
            results.append({"step": i, "tool": name, "ok": True, "result": res})
        except Exception as e:
            results.append({"step": i, "tool": name, "ok": False, "error": str(e)})
            if stop_on_error:
                break
    return {"ok": True, "count": len(results), "results": results}


@tool("system_health_score", "0-100 PC health score with top issues", {}, category="sys")
def system_health_score():
    issues = []
    score = 100
    vm = psutil.virtual_memory()
    if vm.percent > 85:
        score -= 20
        issues.append(f"RAM at {vm.percent}%")
    elif vm.percent > 70:
        score -= 10
        issues.append(f"RAM at {vm.percent}%")
    try:
        for p in psutil.disk_partitions():
            try:
                u = psutil.disk_usage(p.mountpoint)
                if u.percent > 92:
                    score -= 25
                    issues.append(f"Disk {p.mountpoint} {u.percent}% full")
                elif u.percent > 80:
                    score -= 10
                    issues.append(f"Disk {p.mountpoint} {u.percent}% full")
            except Exception:
                pass
    except Exception:
        pass
    # startup bloat
    startup_count = 0
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run")
        i = 0
        while True:
            try:
                winreg.EnumValue(key, i); startup_count += 1; i += 1
            except OSError:
                break
    except Exception:
        pass
    if startup_count > 10:
        score -= 15
        issues.append(f"{startup_count} startup apps")
    elif startup_count > 5:
        score -= 5
        issues.append(f"{startup_count} startup apps")
    try:
        if os.path.exists(r"C:\Program Files (x86)\Windows Defender\MpCmdRun.exe") is False and os.path.exists(r"C:\Program Files\Windows Defender\MpCmdRun.exe") is False:
            issues.append("Defender CLI not found")
    except Exception:
        pass
    score = max(0, score)
    return {"ok": True, "score": score, "issues": issues}


@tool("suggest_fixes", "Return safe one-click fix suggestions based on current health", {}, category="sys")
def suggest_fixes():
    fixes = []
    try:
        h = system_health_score()
        for iss in h.get("issues", []):
            if "RAM" in iss:
                fixes.append({"issue": iss, "action": "run list_processes to find top RAM hogs", "tool": "list_processes"})
            if "Disk" in iss:
                fixes.append({"issue": iss, "action": "scan_junk and clean_junk", "tool": "scan_junk"})
            if "startup" in iss.lower():
                fixes.append({"issue": iss, "action": "list_startup and disable unnecessary", "tool": "list_startup"})
    except Exception as e:
        return {"ok": False, "error": str(e)}
    return {"ok": True, "count": len(fixes), "suggestions": fixes}


@tool("screenshot_annotate", "Screenshot + crosshair at last mouse/click position", {}, category="vision")
def screenshot_annotate():
    try:
        import ctypes
        class POINT(ctypes.Structure):
            _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
        pt = POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
        try:
            from tools.vision import capture_screen_vision
            vis = capture_screen_vision()
            return {"ok": True, "cursor": {"x": pt.x, "y": pt.y}, "width": vis.get("width"), "height": vis.get("height"), "ocr_sample": vis.get("ocr_sample", "")[:1200]}
        except Exception:
            return {"ok": True, "cursor": {"x": pt.x, "y": pt.y}}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@tool("update_check", "Check GitHub Releases for latest Dex Agent version", {}, category="core")
def update_check():
    try:
        import requests
        r = requests.get("https://api.github.com/repos/saudinjakubovic/dex-agent/releases/latest", timeout=10)
        data = r.json()
        latest = data.get("tag_name", "")
        current = "v1.1.0"
        return {"ok": True, "current": current, "latest": latest, "update_available": latest and latest != current, "url": data.get("html_url", "")}
    except Exception as e:
        return {"ok": False, "error": str(e)}
