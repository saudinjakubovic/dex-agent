"""Dex Agent v0.8.8 - daemon with big token banner, async pool, lazy mega categories."""
import asyncio
import inspect
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import websockets

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config, guard, registry, plugins
import dashboard
from db import DB

C = config.CONFIG
DBI = DB()
POOL = ThreadPoolExecutor(max_workers=8)
VERSION = "1.1.0"

G, R, Y, B, CYN, X = "\033[92m", "\033[91m", "\033[93m", "\033[96m", "\033[96m", "\033[0m"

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


def big_token_banner(token, tool_count, plugin_count):
    line = "=" * 68
    print(f"{CYN}{line}{X}", flush=True)
    print(f"{G}  DEX AGENT v{VERSION} — LIVE{X}", flush=True)
    print("", flush=True)
    print(f"{Y}  TOKEN (copy into deck):{X}", flush=True)
    print("", flush=True)
    # giant spaced token with blocks around
    tok_upper = token.upper()
    spaced = " ".join(tok_upper)
    print(f"{Y}  ██  {spaced}  ██{X}", flush=True)
    print("", flush=True)
    print(f"  ws://{C.host}:{C.port}   tools={tool_count}   plugins={plugin_count}", flush=True)
    print(f"{CYN}{line}{X}", flush=True)
    print("", flush=True)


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


@registry.tool("reload_plugins", "Reload plugins from /plugins folder", {}, category="core")
def reload_plugins():
    return plugins.load_plugins(verbose=False)


@registry.tool("list_plugins", "List loaded plugins + errors", {}, category="core")
def list_plugins():
    return plugins.list_loaded()


@registry.tool("export_actions_json", "Export last N action log rows as JSON", {"limit": "number?"}, category="core")
def export_actions_json(limit=200):
    return {"ok": True, "count": int(limit), "actions": DBI.export_last(limit)}


@registry.tool("dex_version", "Return Dex Agent version, tool count, plugins count", {}, category="core")
def dex_version():
    return {
        "ok": True,
        "version": VERSION,
        "tools": len(registry.list_names()),
        "plugins": len(plugins.list_loaded().get("loaded", [])),
    }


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
                log("BAD TOKEN ✗ — token mismatch", R)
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
        guard.set_approved(approved)
        try:
            loop = asyncio.get_event_loop()
            res = await loop.run_in_executor(POOL, lambda: t["fn"](**args))
            ok, err = True, None
        finally:
            guard.set_approved(False)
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
        "data": res, "error": err, "hint": ("try another tool or fix args" if err else None), "log_id": d,
    }))


async def main():
    registry.load_all()
    pl = plugins.load_plugins()
    plugins.start_watcher()
    names = registry.list_names()
    # auto-copy token to Windows clipboard for convenience
    try:
        import subprocess
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", f"Set-Clipboard -Value '{C.token}'"], timeout=8)
        log("token auto-copied to clipboard", G)
    except Exception:
        pass
    big_token_banner(C.token, len(names), len(pl.get("loaded", [])))
    log(f"tools loaded ({len(names)}): {', '.join(names[:60])}{' ...' if len(names) > 60 else ''}")
    if pl.get("loaded"):
        log(f"plugins loaded: {', '.join(pl['loaded'])}", Y)
    log(f"listening on ws://{C.host}:{C.port}")
    log("ready. waiting for extension...")
    dashboard.start_dashboard("127.0.0.1", C.port + 1)
    async with websockets.serve(handle, C.host, C.port):
        await asyncio.Future()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log("shutdown", Y)
