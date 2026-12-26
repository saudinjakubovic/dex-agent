"""Dex Agent v0.4.2 - real PC app/game finder (word + alias matching, multi-drive)."""
import os
import re
import string
import subprocess
import time
import webbrowser
from pathlib import Path
from registry import tool

SKIP_NAMES = {
    "windows", "system32", "syswow64", "winsxs", "programdata",
    "$recycle.bin", "recovery", "perflogs", "boot", "node_modules", ".git",
    "appdata", "temp", "cache", "microsoft", "windowsapps",
}

ALIASES = {
    "gta": ["grand theft auto", "gta_sa", "gta-san", "gta sa"],
    "gta sa": ["gta_sa", "gta san andreas", "grand theft auto san andreas"],
    "san andreas": ["gta_sa", "gta san andreas", "grand theft auto san andreas"],
    "cs2": ["counter-strike 2", "cs2.exe"],
    "csgo": ["counter-strike global offensive"],
}


def _norm_text(s):
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def _tokens(s):
    return [w for w in _norm_text(s).split() if len(w) >= 2]


def _expand_queries(raw):
    q = _norm_text(raw)
    out = {q}
    if q in ALIASES:
        out.update(ALIASES[q])
    for k, vals in ALIASES.items():
        if k in q:
            out.update(vals)
            out.update([q.replace(k, v) for v in vals])
    return [x for x in out if x]


def _score(query, candidate):
    q_tokens = _tokens(query)
    c_tokens = _tokens(candidate)
    if not q_tokens or not c_tokens:
        return 0
    score = 0
    for qt in q_tokens:
        for ct in c_tokens:
            if qt == ct:
                score += 2
            elif qt in ct or ct in qt:
                score += 1
    return score


def _is_skipped(path: Path):
    low = path.name.lower()
    if low in SKIP_NAMES:
        return True
    parts = {p.lower() for p in path.parts}
    return bool(parts & SKIP_NAMES)


def _find_exe_in(folder: Path, max_depth=2):
    if not folder.is_dir():
        return None
    best = None
    best_score = -1
    try:
        stack = [(folder, 0)]
        while stack:
            cur, depth = stack.pop()
            if depth > max_depth:
                continue
            for entry in cur.iterdir():
                if entry.is_dir():
                    if not _is_skipped(entry):
                        stack.append((entry, depth + 1))
                elif entry.suffix.lower() in (".exe", ".bat", ".cmd"):
                    low = entry.name.lower()
                    if any(x in low for x in ("unins", "vcredist", "dxsetup", "setup", "crash", "helper")):
                        continue
                    sc = 3 if any(x in low for x in ("gta", "game", "main", "launcher")) else 1
                    if sc > best_score:
                        best_score = sc
                        best = entry
    except Exception:
        pass
    return best


def _search_start_menu(raw):
    queries = _expand_queries(raw)
    for root in [
        os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs"),
        r"C:\ProgramData\Microsoft\Windows\Start Menu\Programs",
    ]:
        p = Path(root)
        if not p.exists():
            continue
        for lnk in p.rglob("*.lnk"):
            if any(_score(q, lnk.stem) >= 2 for q in queries):
                return lnk
    return None


def _steam_libraries():
    libs = []
    for root in [
        os.path.expandvars(r"%ProgramFiles(x86)%\Steam"),
        os.path.expandvars(r"%ProgramFiles%\Steam"),
        r"C:\Steam", r"D:\Steam", r"E:\Steam",
    ]:
        vdf = Path(root) / "steamapps" / "libraryfolders.vdf"
        if vdf.exists():
            libs.append(Path(root) / "steamapps")
            try:
                txt = vdf.read_text(encoding="utf-8", errors="ignore")
                for m in re.finditer(r'"path"\s+"([^"]+)"', txt):
                    lib = Path(m.group(1).replace("\\\\", "\\"))
                    libs.append(lib / "steamapps")
            except Exception:
                pass
    return [p for p in libs if p.exists()]


def _steam_games():
    games = []
    for app_dir in _steam_libraries():
        for acf in app_dir.glob("appmanifest_*.acf"):
            try:
                txt = acf.read_text(encoding="utf-8", errors="ignore")
                nm = re.search(r'"name"\s+"([^"]+)"', txt)
                im = re.search(r'"appid"\s+"(\d+)"', txt)
                dm = re.search(r'"installdir"\s+"([^"]+)"', txt)
                if nm and im:
                    gdir = app_dir / "common" / (dm.group(1) if dm else nm.group(1))
                    games.append({"name": nm.group(1), "appid": im.group(1), "dir": str(gdir)})
            except Exception:
                pass
    return games


def _scan_drives(raw, max_seconds=20):
    queries = _expand_queries(raw)
    drives = []
    for letter in string.ascii_uppercase:
        d = Path(f"{letter}:\\")
        if d.exists():
            drives.append(d)

    # search user folders first (fast), then other drives
    priority = [
        Path(os.path.expandvars(r"%USERPROFILE%\Desktop")),
        Path(os.path.expandvars(r"%USERPROFILE%\Documents")),
        Path(os.path.expandvars(r"%USERPROFILE%\Downloads")),
        Path(os.path.expandvars(r"%USERPROFILE%\Games")),
    ]
    roots = [p for p in priority if p.exists()]
    for d in drives:
        roots.append(d)

    t0 = time.time()
    for root in roots:
        for dirpath, dirnames, filenames in os.walk(root):
            if time.time() - t0 > max_seconds:
                return None, None
            dp = Path(dirpath)
            dirnames[:] = [
                d for d in dirnames
                if d.lower() not in SKIP_NAMES and not any(ch in d for ch in ("$", "."))
            ]
            # folder match
            if any(_score(q, dp.name) >= 2 for q in queries) and dp != root:
                exe = _find_exe_in(dp)
                if exe:
                    return str(exe), str(dp)
            # file match
            for f in filenames:
                if f.lower().endswith((".exe", ".bat", ".cmd", ".lnk")):
                    if any(_score(q, f) >= 2 for q in queries):
                        return str(dp / f), dirpath
    return None, None


def find_app(name=None, query=None, app=None, title=None):
    raw = (name or query or app or title or "").strip()
    if not raw:
        return {"found": False, "error": "empty name"}

    if os.path.isfile(raw):
        return {"found": True, "type": "file", "name": Path(raw).name, "path": raw}
    if os.path.isdir(raw):
        exe = _find_exe_in(Path(raw))
        if exe:
            return {"found": True, "type": "file", "name": exe.name, "path": str(exe)}
        return {"found": False, "name": raw, "error": "folder has no exe"}

    # 1. Start Menu
    lnk = _search_start_menu(raw)
    if lnk:
        return {"found": True, "type": "start_menu", "name": lnk.stem, "path": str(lnk)}

    # 2. Steam
    for g in _steam_games():
        if any(_score(q, g["name"]) >= 2 for q in _expand_queries(raw)):
            return {"found": True, "type": "steam", "name": g["name"], "appid": g["appid"], "dir": g["dir"]}

    # 3. Registry App Paths
    try:
        import winreg
        for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            try:
                k = winreg.OpenKey(hive, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths")
                i = 0
                while True:
                    try:
                        sub = winreg.EnumKey(k, i)
                        if any(_score(q, sub) >= 2 for q in _expand_queries(raw)):
                            sk = winreg.OpenKey(k, sub)
                            val, _ = winreg.QueryValueEx(sk, "")
                            return {"found": True, "type": "registry", "name": sub, "path": val}
                        i += 1
                    except OSError:
                        break
            except Exception:
                pass
    except Exception:
        pass

    # 4. Drive / folder scan (handles cracked games like GTA San Andreas in Documents)
    exe, folder = _scan_drives(raw)
    if exe:
        return {"found": True, "type": "folder_scan", "name": raw, "path": exe, "dir": folder}

    return {"found": False, "name": raw}


@tool("find_app", "Find where an app or game is installed (searches Start Menu, Steam, Registry, all drives)", {"name": "string"}, category="apps")
def find_app_tool(name=None, query=None, app=None, title=None):
    return find_app(name, query, app, title)


@tool("launch_app", "Launch an app or game by name or full path", {"name": "string"}, category="apps")
def launch_app(name=None, query=None, app=None, path=None, title=None):
    raw = (path or name or query or app or title or "").strip()
    if not raw:
        return {"ok": False, "error": "empty name/path"}

    if os.path.isfile(raw):
        try:
            subprocess.Popen([raw], cwd=str(Path(raw).parent))
            return {"ok": True, "launched": raw, "via": "direct_exe"}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    if os.path.isdir(raw):
        exe = _find_exe_in(Path(raw))
        if exe:
            try:
                subprocess.Popen([str(exe)], cwd=str(exe.parent))
                return {"ok": True, "launched": str(exe), "via": "direct_folder_exe"}
            except Exception as e:
                return {"ok": False, "error": str(e)}
        return {"ok": False, "error": "no exe in folder"}

    res = find_app(raw)
    if not res.get("found"):
        return {"ok": False, "error": f"could not find '{raw}' on this PC"}

    try:
        if res["type"] == "steam":
            os.startfile(f"steam://rungameid/{res['appid']}")
            return {"ok": True, "launched": res["name"], "via": "steam", "appid": res["appid"]}
        if res["type"] == "start_menu":
            os.startfile(res["path"])
            return {"ok": True, "launched": res["name"], "via": "start_menu", "path": res["path"]}
        if res["type"] in ("registry", "folder_scan", "file"):
            subprocess.Popen([res["path"]], cwd=str(Path(res["path"]).parent))
            return {"ok": True, "launched": res["name"], "via": res["type"], "path": res["path"]}
        return {"ok": False, "error": "unknown launch type"}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@tool("launch_steam_game", "Launch a Steam game by appid or name", {"appid_or_name": "string"}, category="apps")
def launch_steam_game(appid_or_name=None, name=None, query=None, app=None):
    raw = str(appid_or_name or name or query or app or "").strip()
    if not raw:
        return {"ok": False, "error": "missing game name/appid"}
    if raw.isdigit():
        os.startfile(f"steam://rungameid/{raw}")
        return {"ok": True, "launched": raw, "via": "steam_id"}
    for g in _steam_games():
        if any(_score(q, g["name"]) >= 2 for q in _expand_queries(raw)):
            os.startfile(f"steam://rungameid/{g['appid']}")
            return {"ok": True, "launched": g["name"], "appid": g["appid"], "via": "steam"}
    res = find_app(raw)
    if res.get("found") and res.get("type") == "steam":
        os.startfile(f"steam://rungameid/{res['appid']}")
        return {"ok": True, "launched": res["name"], "appid": res["appid"], "via": "steam"}
    return {"ok": False, "error": f"Steam game '{raw}' not found"}


@tool("open_url", "Open URL in default browser", {"url": "string"}, category="apps")
def open_url(url):
    webbrowser.open(url)
    return {"opened": url}


@tool("open_folder", "Open folder in Explorer", {"path": "string"}, category="apps")
def open_folder(path):
    os.startfile(path)
    return {"opened": path}


@tool("list_apps", "List installed apps from Start Menu", {}, category="apps")
def list_apps():
    out = []
    for root in [
        os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs"),
        r"C:\ProgramData\Microsoft\Windows\Start Menu\Programs",
    ]:
        p = Path(root)
        if p.exists():
            out.extend(lnk.stem for lnk in p.rglob("*.lnk"))
    return {"count": len(out), "apps": sorted(set(out))[:200]}


@tool("uninstall_app", "Uninstall an app via winget (dry-run default)", {"name": "string", "dry_run": "bool?"}, destructive=True, category="apps")
def uninstall_app(name=None, app=None, dry_run=True):
    target = name or app
    if not target:
        return {"ok": False, "error": "missing app name"}
    if dry_run:
        return {"dry_run": True, "would_uninstall": target}
    r = subprocess.run(f'winget uninstall "{target}" --silent', shell=True, capture_output=True, text=True, timeout=120)
    return {"exit": r.returncode, "stdout": r.stdout[:2000], "stderr": r.stderr[:1000]}


@tool("media_control", "Media keys: play|pause|next|prev|mute|vol_up|vol_down", {"action": "string"}, category="media")
def media_control(action):
    key_map = {"play": "0xB3", "pause": "0xB3", "next": "0xB0", "prev": "0xB1", "mute": "0xAD", "vol_up": "0xAF", "vol_down": "0xAE"}
    vk = key_map.get(action)
    if not vk:
        return {"error": f"unknown media action: {action}"}
    subprocess.run(["powershell", "-NoProfile", "-Command", f"$w=New-Object -ComObject WScript.Shell; $w.SendKeys([char]{int(vk,16)})"], timeout=10)
    return {"action": action, "sent": True}


@tool("notify", "Show a Windows toast notification", {"title": "string", "body": "string"}, category="sys")
def notify(title="Dex Agent", body=""):
    ps = (
        "Add-Type -AssemblyName System.Windows.Forms; "
        "$n=New-Object System.Windows.Forms.NotifyIcon; "
        "$n.Icon=[System.Drawing.SystemIcons]::Information; $n.Visible=$true; "
        f"$n.ShowBalloonTip(5000,'{title}','{body}',[System.Windows.Forms.ToolTipIcon]::Info); "
        "Start-Sleep -Seconds 5; $n.Dispose()"
    )
    subprocess.Popen(["powershell", "-NoProfile", "-Command", ps])
    return {"notified": title}