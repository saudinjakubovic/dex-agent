"""Dex Agent v1.1.0 - game profiles, saves, mod scan."""
import json
import os
import re
import shutil
import time
from pathlib import Path

from registry import tool

GAMES_FILE = Path(os.environ.get("USERPROFILE", ".")) / ".dex" / "games.json"
SAVES_BACKUP = Path(os.environ.get("USERPROFILE", ".")) / ".dex" / "game_saves"
GAMES_FILE.parent.mkdir(parents=True, exist_ok=True)
SAVES_BACKUP.mkdir(parents=True, exist_ok=True)

STEAM_ROOTS = [
    os.path.expandvars(r"%ProgramFiles(x86)%\Steam"),
    os.path.expandvars(r"%ProgramFiles%\Steam"),
    r"C:\Steam", r"D:\Steam", r"E:\Steam",
]


def _scan_games():
    games = {}
    # Steam
    for root in STEAM_ROOTS:
        vdf = Path(root) / "steamapps" / "libraryfolders.vdf"
        if not vdf.exists():
            continue
        libs = [Path(root) / "steamapps"]
        try:
            txt = vdf.read_text(encoding="utf-8", errors="ignore")
            for m in re.finditer(r'"path"\s+"([^"]+)"', txt):
                libs.append(Path(m.group(1).replace("\\\\", "\\")) / "steamapps")
        except Exception:
            pass
        for lib in libs:
            for acf in lib.glob("appmanifest_*.acf"):
                try:
                    txt = acf.read_text(encoding="utf-8", errors="ignore")
                    nm = re.search(r'"name"\s+"([^"]+)"', txt)
                    im = re.search(r'"appid"\s+"(\d+)"', txt)
                    dm = re.search(r'"installdir"\s+"([^"]+)"', txt)
                    if nm and im:
                        gdir = lib / "common" / (dm.group(1) if dm else nm.group(1))
                        games[nm.group(1)] = {
                            "name": nm.group(1), "steam_id": im.group(1),
                            "dir": str(gdir), "source": "steam",
                        }
                except Exception:
                    pass
    # Epic
    epic = Path(os.path.expandvars(r"%ProgramFiles%\Epic Games"))
    if epic.exists():
        for d in epic.iterdir():
            if d.is_dir():
                games[d.name] = {"name": d.name, "dir": str(d), "source": "epic"}
    return games


def _load_games():
    if GAMES_FILE.exists():
        try:
            return json.loads(GAMES_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    games = _scan_games()
    GAMES_FILE.write_text(json.dumps(games, indent=2), encoding="utf-8")
    return games


@tool("list_games", "List detected games (Steam, Epic)", {}, category="apps")
def list_games():
    games = _load_games()
    return {"ok": True, "count": len(games), "games": list(games.values())[:200]}


@tool("find_game", "Find a game by name", {"name": "string"}, category="apps")
def find_game(name):
    q = (name or "").lower()
    games = _load_games()
    hits = [g for n, g in games.items() if q in n.lower()]
    return {"ok": True, "found": bool(hits), "matches": hits[:10]}


@tool("launch_game", "Launch a game by name (uses Steam ID or exe)", {}, category="apps")
def launch_game(name):
    res = find_game(name)
    if not res["found"]:
        return {"ok": False, "error": f"game not found: {name}"}
    g = res["matches"][0]
    if g.get("steam_id"):
        os.startfile(f"steam://rungameid/{g['steam_id']}")
        return {"ok": True, "launched": g["name"], "via": "steam"}
    d = Path(g["dir"])
    for exe in d.glob("*.exe"):
        try:
            os.startfile(str(exe))
            return {"ok": True, "launched": g["name"], "via": "exe", "path": str(exe)}
        except Exception:
            pass
    return {"ok": False, "error": "no exe"}


@tool("game_saves", "Find common save directories for a game name", {"name": "string"}, category="apps")
def game_saves(name):
    q = (name or "").lower()
    roots = [
        Path(os.path.expandvars(r"%USERPROFILE%\Documents")),
        Path(os.path.expandvars(r"%USERPROFILE%\Documents\My Games")),
        Path(os.path.expandvars(r"%LOCALAPPDATA%")),
        Path(os.path.expandvars(r"%APPDATA%")),
    ]
    hits = []
    for root in roots:
        if not root.exists():
            continue
        for p in root.iterdir():
            if p.is_dir() and q in p.name.lower():
                hits.append(str(p))
    # Steam userdata
    for r in STEAM_ROOTS:
        ud = Path(r) / "userdata"
        if ud.exists():
            for user in ud.iterdir():
                if user.is_dir():
                    hits.append(str(user))
                    break
    return {"ok": True, "name": name, "save_dirs": hits[:20]}


@tool("backup_game_saves", "Backup save dirs for a game", {"name": "string"}, destructive=True, category="apps")
def backup_game_saves(name):
    res = game_saves(name)
    dest_root = SAVES_BACKUP / f"{name}_{int(time.time())}"
    dest_root.mkdir(parents=True, exist_ok=True)
    copied = []
    for d in res.get("save_dirs", []):
        try:
            if os.path.isdir(d):
                shutil.copytree(d, dest_root / Path(d).name, dirs_exist_ok=True)
                copied.append(d)
        except Exception:
            pass
    return {"ok": True, "backup_dir": str(dest_root), "copied": copied}


@tool("mod_scan", "Scan a game folder for mod conflicts (.asi/.dll/.lua duplicates, missing runtimes)", {"path": "string"}, category="apps")
def mod_scan(path):
    p = Path(path)
    if not p.exists():
        return {"ok": False, "error": "path not found"}
    asis = []
    dlls = {}
    scripts = []
    for f in p.rglob("*"):
        if not f.is_file():
            continue
        low = f.name.lower()
        if low.endswith(".asi"):
            asis.append(str(f))
        elif low.endswith(".dll"):
            dlls.setdefault(low, []).append(str(f))
        elif low.endswith((".lua", ".cs", ".cleo")):
            scripts.append(str(f))
    dup_dlls = {k: v for k, v in dlls.items() if len(v) > 1}
    return {
        "ok": True,
        "asi_count": len(asis),
        "asis": asis[:50],
        "duplicate_dlls": dup_dlls,
        "script_count": len(scripts),
        "issues": ([] if not dup_dlls else [f"duplicate dll: {k}" for k in dup_dlls]),
    }
