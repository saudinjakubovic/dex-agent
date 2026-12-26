from pathlib import Path
import re

R = Path.cwd()

def w(p, c):
    x = R / p
    x.parent.mkdir(parents=True, exist_ok=True)
    x.write_text(c, encoding="utf-8")
    print("wrote", p)

# ---------- dexagent.bat ----------
w("dexagent.bat", r'''@echo off
title Dex Agent v0.6.1 - live log
cd /d "%~dp0"
set PYTHONUNBUFFERED=1
if not exist daemon\main.py (
  echo [DEX] daemon\main.py not found.
  pause
  exit /b 1
)
python -c "import websockets, psutil" 2>nul
if errorlevel 1 (
  echo [DEX] installing requirements...
  python -m pip install -r daemon\requirements.txt
)
python daemon\main.py
pause
''')

# ---------- daemon/plugins.py ----------
w("daemon/plugins.py", '''"""Dex Agent v0.6.1 - live plugin loader."""
import importlib.util
import sys
import time
import traceback
from pathlib import Path
import registry

ROOT = Path(__file__).resolve().parent.parent
PLUGINS_DIR = ROOT / "plugins"
PLUGINS_DIR.mkdir(parents=True, exist_ok=True)
_loaded = {}


def load_plugins(verbose=True):
    loaded_names, errors = [], []
    for py in sorted(PLUGINS_DIR.glob("*.py")):
        if py.name.startswith("_"):
            continue
        mtime = py.stat().st_mtime
        if py.name in _loaded and _loaded[py.name] == mtime:
            continue
        mod_name = f"dex_plugin_{py.stem}"
        try:
            spec = importlib.util.spec_from_file_location(mod_name, py)
            mod = importlib.util.module_from_spec(spec)
            sys.modules[mod_name] = mod
            spec.loader.exec_module(mod)
            _loaded[py.name] = mtime
            loaded_names.append(py.stem)
        except Exception as e:
            errors.append({"file": py.name, "error": str(e), "trace": traceback.format_exc()[-500:]})
    if verbose and (loaded_names or errors):
        print(f"\\033[96m[PLUGIN]\\033[0m loaded: {loaded_names} errors: {len(errors)}", flush=True)
    return {"loaded": loaded_names, "errors": errors}


def start_watcher(interval=2.0):
    import threading

    def _loop():
        while True:
            time.sleep(interval)
            try:
                for py in PLUGINS_DIR.glob("*.py"):
                    if py.name.startswith("_"):
                        continue
                    if _loaded.get(py.name) != py.stat().st_mtime:
                        load_plugins()
                        break
            except Exception:
                pass

    threading.Thread(target=_loop, daemon=True).start()
''')

# ---------- daemon/main.py ----------
w("daemon/main.py", '''"""Dex Agent v0.6.1 - fast daemon with plugin hot-reload + arg sanitizer + approval."""
import asyncio
import inspect
import json
import sys
import time
from pathlib import Path
import websockets

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config, guard, registry, plugins
from db import DB

C = config.CONFIG
DBI = DB()
G, R, Y, B, X = "\\033[92m", "\\033[91m", "\\033[93m", "\\033[96m", "\\033[0m"

ARG_ALIASES = {
    "cmd": ["command", "shell", "script"],
    "command": ["cmd", "shell", "script"],
    "name": ["app", "query", "title", "process", "game"],
    "path": ["folder", "file", "dir", "root", "target"],
    "root": ["path", "dir"],
    "pattern": ["query", "name", "search", "glob"],
    "text": ["content", "value"],
    "content": ["text", "value"],
    "appid_or_name": ["name", "appid", "game", "query"],
}


def log(m, c=""):
    print(f"{c}[DEX]{X} {m}", flush=True)


def safe_json(obj):
    try:
        return json.dumps(obj, default=str)
    except Exception:
        return json.dumps({"error": "unserializable"})


def sanitize_args(fn, args):
    if not isinstance(args, dict):
        return {}
    if "args" in args and isinstance(args["args"], dict) and len(args) <= 2:
        args = args["args"]
    sig = inspect.signature(fn)
    valid = set(sig.parameters.keys())
    accepts_kwargs = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values())
    clean = {}
    for k, v in args.items():
        if k in valid:
            clean[k] = v
    for target, aliases in ARG_ALIASES.items():
        if target in valid and target not in clean:
            for a in aliases:
                if a in args and args[a] is not None:
                    clean[target] = args[a]
                    break
    if accepts_kwargs:
        for k, v in args.items():
            if k not in clean:
                clean[k] = v
    return clean


@registry.tool("reload_plugins", "Reload plugins from /plugins folder without restarting daemon", {}, category="core")
def reload_plugins():
    return plugins.load_plugins(verbose=False)


async def handle(ws):
    log(f"client connected: {ws.remote_address}", G)
    try:
        async for raw in ws:
            try:
                msg = json.loads(raw)
            except Exception:
                await ws.send(safe_json({"type": "error", "error": "bad_json"}))
                continue

            mtype = msg.get("type")
            if msg.get("token") != C.token:
                await ws.send(safe_json({
                    "type": "tool_result", "id": msg.get("id"), "tool": msg.get("tool"),
                    "ok": False, "error": "bad_token",
                }))
                continue

            if mtype == "ping":
                await ws.send(safe_json({"type": "pong"}))
            elif mtype == "tool_call":
                await run_tool(ws, msg)
            elif mtype == "approve":
                await run_tool(ws, {
                    "id": msg.get("id") or "approve",
                    "tool": msg.get("tool"),
                    "args": msg.get("args") or {},
                    "approved": True,
                })
    except websockets.ConnectionClosed:
        pass
    except Exception as e:
        log(f"handler error: {e}", R)
    finally:
        log("client disconnected", Y)


async def run_tool(ws, msg):
    tid = msg.get("id") or "0"
    name = msg.get("tool")
    raw_args = msg.get("args") or {}
    dry = msg.get("dry_run", False)
    approved = bool(msg.get("approved"))
    log(f"<- {name} {json.dumps(raw_args)[:160]}", B)

    t = registry.get(name)
    if not t:
        err = f"unknown tool: {name}"
        log(f"-> BLOCKED: {err}", R)
        d = DBI.log(name, raw_args, False, dry, error=err)
        await ws.send(safe_json({
            "type": "tool_result", "id": tid, "tool": name, "ok": False,
            "error": "unknown_tool", "message": err, "log_id": d,
        }))
        return

    args = sanitize_args(t["fn"], raw_args)

    # If destructive and not approved yet -> ask YES/NO unless caller explicitly asked dry_run=True
    if t["destructive"] and not dry and not approved:
        log(f"-> NEEDS APPROVAL for {name}", Y)
        d = DBI.log(name, args, False, False, error="needs_approval", result={"action": name, "args": args})
        await ws.send(safe_json({
            "type": "tool_result", "id": tid, "tool": name, "ok": False,
            "needs_approval": True,
            "reason": f"Destructive tool '{name}' needs your approval",
            "cmd": json.dumps(args)[:300],
            "log_id": d,
        }))
        return

    t0 = time.time()
    try:
        res = await asyncio.get_event_loop().run_in_executor(None, lambda: t["fn"](**args))
        ok, err = True, None
    except guard.NeedsApproval as e:
        log(f"-> NEEDS APPROVAL: {e.cmd}", Y)
        d = DBI.log(name, args, False, dry, error="needs_approval", result={"cmd": e.cmd})
        await ws.send(safe_json({
            "type": "tool_result", "id": tid, "tool": name, "ok": False,
            "needs_approval": True, "reason": e.message, "cmd": e.cmd, "log_id": d,
        }))
        return
    except guard.GuardError as e:
        ok, err, res = False, f"{e.code}: {e.message}", {"error": e.code}
    except TypeError as e:
        ok, err, res = False, f"bad_args: {e}", {"ok": False, "error": f"bad_args: {e}"}
    except Exception as e:
        ok, err, res = False, f"{type(e).__name__}: {e}", {"ok": False, "error": str(e)}

    dur = int((time.time() - t0) * 1000)
    log(f"-> {'result' if ok else 'BLOCKED'} ({dur}ms): {err or str(res)[:220]}", G if ok else R)

    d = DBI.log(name, args, ok, dry, error=err, result=res, duration_ms=dur)
    await ws.send(safe_json({
        "type": "tool_result", "id": tid, "tool": name, "ok": ok,
        "dry_run": dry, "duration_ms": dur,
        "data": res, "error": err, "log_id": d,
    }))


async def main():
    registry.load_all()
    pl = plugins.load_plugins()
    plugins.start_watcher()
    names = registry.list_names()
    log(f"tools loaded ({len(names)}): {', '.join(names)}")
    if pl.get("loaded"):
        log(f"plugins loaded: {', '.join(pl['loaded'])}", Y)
    log(f"token: {C.token}", Y)
    log(f"listening on ws://{C.host}:{C.port}")
    log("ready. waiting for extension...")
    async with websockets.serve(handle, C.host, C.port):
        await asyncio.Future()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log("shutdown", Y)
''')

# ---------- extension/manifest.json ----------
mpath = R / "extension" / "manifest.json"
if mpath.exists():
    txt = mpath.read_text(encoding="utf-8")
    txt = re.sub(r'"version"\s*:\s*"[^"]+"', '"version": "0.6.1"', txt)
    mpath.write_text(txt, encoding="utf-8")
    print("bumped manifest.json to 0.6.1")

print("v0.6.1 daemon + bat done — now run part 2 for common.js")