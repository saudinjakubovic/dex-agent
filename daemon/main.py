"""Dex Agent - daemon entry point. WebSocket server + live CMD log."""
import asyncio
import json
import sys
from pathlib import Path
import websockets

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config, guard, registry
from db import DB

C = config.CONFIG
DBI = DB()
G, R, Y, B, X = "\033[92m", "\033[91m", "\033[93m", "\033[96m", "\033[0m"


def log(msg, color=""):
    print(f"{color}[DEX]{X} {msg}", flush=True)


async def handle(ws):
    log(f"client connected: {ws.remote_address}", G)
    try:
        async for raw in ws:
            try: msg = json.loads(raw)
            except Exception:
                await ws.send(json.dumps({"type": "error", "error": "bad_json"}))
                continue
            if msg.get("token") != C.token:
                await ws.send(json.dumps({"type": "tool_result", "id": msg.get("id"), "ok": False, "error": "bad_token", "message": "pairing token mismatch"}))
                continue
            if msg.get("type") == "ping":
                await ws.send(json.dumps({"type": "pong"}))
            elif msg.get("type") == "tool_call":
                await run_tool(ws, msg)
    except websockets.ConnectionClosed:
        pass
    finally:
        log("client disconnected", Y)


async def run_tool(ws, msg):
    tid = msg.get("id") or "0"
    name = msg.get("tool")
    args = msg.get("args") or {}
    dry_run = msg.get("dry_run", False)
    log(f"<- tool_call: {name} {json.dumps(args)[:160]}", B)
    t = registry.get(name)
    if not t:
        await ws.send(json.dumps({"type": "tool_result", "id": tid, "ok": False, "error": "unknown_tool"}))
        return
    try:
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, lambda: t["fn"](**args))
        ok, err = True, None
    except guard.GuardError as e:
        ok, err, result = False, f"{e.code}: {e.message}", {"error": e.code}
    except Exception as e:
        ok, err, result = False, f"{type(e).__name__}: {e}", {"error": str(e)}
    log(f"-> {'result' if ok else 'BLOCKED'}: {err or str(result)[:160]}", G if ok else R)
    dbid = DBI.log(name, args, ok, dry_run, error=err, result=result)
    await ws.send(json.dumps({"type": "tool_result", "id": tid, "ok": ok, "dry_run": dry_run, "data": result, "error": err, "log_id": dbid}))


async def main():
    names = registry.load_all()
    log(f"tools loaded: {', '.join(names)}")
    log(f"token: {C.token}", Y)
    log(f"listening on ws://{C.host}:{C.port}")
    log("ready. waiting for extension...")
    async with websockets.serve(handle, C.host, C.port):
        await asyncio.Future()


if __name__ == "__main__":
    try: asyncio.run(main())
    except KeyboardInterrupt: log("shutdown", Y)
