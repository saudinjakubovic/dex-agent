"""Dex Agent v0.8.9 - waiters + agent_health + clipboard_history + open_chat_url + speak + screen_record."""
import os
import subprocess
import time
from pathlib import Path

import psutil
from registry import tool


@tool("wait_for_file", "Wait until a file or folder exists (timeout in seconds)", {"path": "string", "timeout": "number?"}, category="sys")
def wait_for_file(path, timeout=30):
    end = time.time() + int(timeout)
    p = Path(path)
    while time.time() < end:
        if p.exists():
            return {"ok": True, "exists": True, "path": str(p), "waited_s": round(int(timeout) - (end - time.time()), 1)}
        time.sleep(0.5)
    return {"ok": False, "exists": False, "path": str(p), "error": f"timeout {timeout}s"}


@tool("wait_for_process", "Wait until process appears (or exits if wait_for_exit=true)", {"name": "string", "timeout": "number?", "wait_for_exit": "bool?"}, category="sys")
def wait_for_process(name, timeout=30, wait_for_exit=False):
    target = (name or "").lower()
    if not target.endswith(".exe"):
        target += ".exe"
    end = time.time() + int(timeout)
    while time.time() < end:
        running = any((p.info["name"] or "").lower() == target for p in psutil.process_iter(["name"]))
        if wait_for_exit and not running:
            return {"ok": True, "exited": True, "name": target}
        if not wait_for_exit and running:
            return {"ok": True, "running": True, "name": target}
        time.sleep(0.5)
    return {"ok": False, "name": target, "error": f"timeout {timeout}s"}


@tool("wait_for_download", "Wait for Steam appmanifest state (install progress) for appid", {"appid": "string", "timeout": "number?"}, category="sys")
def wait_for_download(appid, timeout=120):
    import re
    appid = str(appid).strip()
    end = time.time() + int(timeout)
    while time.time() < end:
        roots = [
            os.path.expandvars(r"%ProgramFiles(x86)%\Steam"),
            os.path.expandvars(r"%ProgramFiles%\Steam"),
            r"C:\Steam", r"D:\Steam", r"E:\Steam",
        ]
        for root in roots:
            acf = Path(root) / "steamapps" / f"appmanifest_{appid}.acf"
            if acf.exists():
                txt = acf.read_text(encoding="utf-8", errors="ignore")
                state = re.search(r'"StateFlags"\s+"(\d+)"', txt)
                down = re.search(r'"BytesDownloaded"\s+"(\d+)"', txt)
                total = re.search(r'"BytesToDownload"\s+"(\d+)"', txt)
                st = int(state.group(1)) if state else 0
                bd = int(down.group(1)) if down else 0
                bt = int(total.group(1)) if total else 0
                pct = round((bd / bt) * 100, 1) if bt else 0
                if st == 4:
                    return {"ok": True, "state": "fully_installed", "pct": 100, "manifest": str(acf)}
                return {"ok": True, "state": "downloading_or_paused", "state_flags": st, "pct": pct, "bytes_downloaded": bd, "bytes_total": bt, "manifest": str(acf)}
        time.sleep(2)
    return {"ok": False, "error": f"timeout waiting for appid {appid}"}


@tool("agent_health", "Report daemon health: db, plugins, version, tools count", {}, category="core")
def agent_health():
    import registry
    import plugins
    from db import DB
    from config import CONFIG
    try:
        db = DB()
        count = db.conn.execute("SELECT COUNT(*) FROM actions").fetchone()[0]
        return {
            "ok": True,
            "db_actions": count,
            "db_path": CONFIG.db_path,
            "tools": len(registry.list_names()),
            "plugins": plugins.list_loaded(),
            "token_ok": bool(CONFIG.token),
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}


@tool("clipboard_history", "Return last clipboard entries captured this session", {}, category="sys")
def clipboard_history():
    # simple: read current only; history session list stored in module global
    global _CLIP_HIST
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", "Get-Clipboard"], capture_output=True, text=True, timeout=8)
        cur = r.stdout.rstrip()
    except Exception:
        cur = ""
    if "_CLIP_HIST" not in globals():
        _CLIP_HIST = []
    if cur and (not _CLIP_HIST or _CLIP_HIST[-1] != cur):
        _CLIP_HIST.append(cur)
        _CLIP_HIST = _CLIP_HIST[-20:]
    return {"ok": True, "current": cur[:2000], "history": _CLIP_HIST}


@tool("open_chat_url", "Open new chat on DeepSeek/ChatGPT/Claude/Gemini/Grok", {"site": "string"}, category="apps")
def open_chat_url(site="deepseek"):
    urls = {
        "deepseek": "https://chat.deepseek.com/",
        "chatgpt": "https://chatgpt.com/",
        "claude": "https://claude.ai/new",
        "gemini": "https://gemini.google.com/app",
        "grok": "https://grok.com/",
    }
    url = urls.get((site or "deepseek").lower(), urls["deepseek"])
    subprocess.Popen(f'start "" "{url}"', shell=True)
    return {"ok": True, "opened": url}


@tool("speak", "Speak text aloud via Windows SAPI TTS", {"text": "string"}, category="sys")
def speak(text):
    safe = (text or "").replace("'", "''")
    ps = f"Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.Speak('{safe}')"
    subprocess.Popen(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps])
    return {"ok": True, "spoken": text[:200]}


@tool("screen_record_start", "Start screen recording to MP4 via ffmpeg (needs ffmpeg)", {"seconds": "number?", "out": "string?"}, category="vision")
def screen_record_start(seconds=5, out=None):
    sec = int(seconds or 5)
    dest = Path(out) if out else Path(os.environ.get("USERPROFILE", ".")) / ".dex" / "screenshots" / f"rec_{int(time.time())}.mp4"
    dest.parent.mkdir(parents=True, exist_ok=True)
    ps = (
        "Add-Type -AssemblyName System.Windows.Forms; "
        "$b=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds; "
        f"$w=$b.Width; $h=$b.Height; "
        f"Start-Process ffmpeg -ArgumentList '-y -f gdigrab -framerate 15 -i desktop -t {sec} "{dest}"' -WindowStyle Hidden"
    )
    try:
        subprocess.Popen(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], timeout=10)
        return {"ok": True, "recording_to": str(dest), "seconds": sec, "note": "ffmpeg must be installed"}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@tool("screen_record_stop", "Stop active screen recording (ffmpeg)", {}, category="vision")
def screen_record_stop():
    try:
        subprocess.run("taskkill /im ffmpeg.exe /f", shell=True, capture_output=True, text=True, timeout=10)
        return {"ok": True, "stopped": True}
    except Exception as e:
        return {"ok": False, "error": str(e)}
