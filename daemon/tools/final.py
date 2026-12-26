"""Dex Agent v1.0.0 - final high-level useful commands."""
import os
import platform
import socket
import time
from pathlib import Path

import psutil
from guard import guard_path
from registry import tool


@tool("quick_system_check", "One-shot health: OS, CPU, RAM, disks, battery, uptime, top 5 RAM processes", {}, category="core")
def quick_system_check():
    vm = psutil.virtual_memory()
    disks = []
    for p in psutil.disk_partitions():
        try:
            u = psutil.disk_usage(p.mountpoint)
            disks.append({"drive": p.mountpoint, "free_gb": round(u.free / 1073741824, 1),
                          "total_gb": round(u.total / 1073741824, 1), "percent": u.percent})
        except Exception:
            pass
    top = []
    for p in psutil.process_iter(["name", "memory_info"]):
        try:
            top.append((p.info["name"], round((p.info["memory_info"].rss or 0) / 1048576, 1)))
        except Exception:
            pass
    top.sort(key=lambda x: x[1], reverse=True)
    b = psutil.sensors_battery()
    return {
        "ok": True,
        "os": platform.platform(),
        "hostname": socket.gethostname(),
        "cpu_percent": psutil.cpu_percent(interval=0.2),
        "ram_percent": vm.percent,
        "ram_used_gb": round(vm.used / 1073741824, 1),
        "ram_total_gb": round(vm.total / 1073741824, 1),
        "uptime_hours": round((time.time() - psutil.boot_time()) / 3600, 1),
        "battery": {"percent": round(b.percent, 1), "plugged": b.power_plugged} if b else None,
        "disks": disks,
        "top_ram": [{"name": n, "mb": m} for n, m in top[:5]],
    }


@tool("quick_scan_clean", "Scan safe Windows junk and report what can be freed (no delete)", {}, category="clean")
def quick_scan_clean():
    try:
        from tools.clean import scan_junk
        return scan_junk()
    except Exception as e:
        return {"ok": False, "error": str(e)}


@tool("whats_on_screen", "Screenshot + OCR sample + cursor + active window title", {}, category="vision")
def whats_on_screen():
    out = {"ok": True}
    try:
        from tools.vision import capture_screen_vision
        vis = capture_screen_vision()
        out["vision"] = {
            "width": vis.get("width"),
            "height": vis.get("height"),
            "cursor": vis.get("cursor"),
            "ocr_sample": vis.get("ocr_sample", "")[:1200],
        }
    except Exception as e:
        out["vision_error"] = str(e)
    try:
        import ctypes
        buf = ctypes.create_unicode_buffer(512)
        hwnd = ctypes.windll.user32.GetForegroundWindow()
        ctypes.windll.user32.GetWindowTextW(hwnd, buf, 512)
        out["active_window"] = buf.value
    except Exception:
        out["active_window"] = ""
    return out


@tool("safe_download_url", "Check URL safety + download to quarantine + Defender scan", {"url": "string", "destination": "string?"}, destructive=True, category="web")
def safe_download_url(url, destination=None):
    try:
        from tools.web import check_url_safety, download_file
        safety = check_url_safety(url)
        if not safety.get("safe"):
            return {"ok": False, "blocked": True, "reason": "url flagged unsafe", "safety": safety}
        res = download_file(url=url, destination=destination)
        return res
    except Exception as e:
        return {"ok": False, "error": str(e)}


@tool("smart_find_app", "Find app/game with word+alias matching across Start Menu, Steam, Registry, drives", {"name": "string"}, category="apps")
def smart_find_app(name):
    try:
        from tools.apps import find_app
        return find_app(name=name)
    except Exception as e:
        return {"ok": False, "error": str(e)}


@tool("agent_report", "Full health: version, tools count, plugins, DB rows, token", {}, category="core")
def agent_report():
    import registry
    import plugins
    from db import DB
    from config import CONFIG
    try:
        db = DB()
        count = db.conn.execute("SELECT COUNT(*) FROM actions").fetchone()[0]
        return {
            "ok": True,
            "version": "1.0.0",
            "tools": len(registry.list_names()),
            "plugins": plugins.list_loaded(),
            "db_actions": count,
            "db_path": CONFIG.db_path,
            "token_set": bool(CONFIG.token),
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}
